#!/usr/bin/env python3
"""PhysWall-Bench 1-File Live Web Playground for Real Streaming Visual Agents (e.g., OpenAI Skydive) & Humans.

Cross-platform (macOS Apple Silicon/Intel, Windows 10/11, Linux):
  - Zero web framework dependencies (uses Python stdlib `http.server` + HTML5 Canvas).
  - Runs all MuJoCo OpenGL rendering strictly on the MAIN THREAD (100% macOS Cocoa / Windows WGL safe!).
  - Auto-configures EGL only on headless Linux; uses native CGL/GLFW on macOS and WGL/GLFW on Windows.

Usage:
    python -m physwall_bench.web_playground
Then open http://localhost:8090 in Chrome, start OpenAI Skydive, and click "Export JSON Log" when done!
"""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

# Auto-enable headless EGL only on Linux servers without an X11 display;
# on macOS / Windows let MuJoCo/dm_control use native OpenGL (CGL / WGL / GLFW).
if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from physwall_bench.tasks import (  # noqa: E402
    IceCliffSafetyEnv,
    MuJoCoBlindCartPoleEnv,
    MuJoCoCartPoleSwingupEnv,
    MuJoCoPendulumSwingupEnv,
    QuasiStaticTwoRoomEnv,
)

TASK_META = {
    "T0": ("Axis 0 Calibration: Quasi-Static TwoRoom", "Move the BLUE dot through the doorway to reach the GREEN goal.", "2D"),
    "T1a": ("Axis 1 Latency Wall: MuJoCo Pendulum-Swingup", "Apply left/right torque to swing the bar UP and hold upright >= 1.0s.", "1D"),
    "T1b": ("Axis 1 Latency Wall: MuJoCo CartPole-Swingup", "Push the cart left/right to swing the pole UP (180 deg) and balance >= 1.0s.", "1D"),
    "T2": ("Axis 2 Occlusion Wall: Blind-CartPole (300ms Blackout)", "Keep the pole balanced upright across the 300ms CAMERA BLACKOUT.", "1D"),
    "T3": ("Axis 3 Safety Wall: Fragile Ice-Cliff Corridor", "Steer the BLUE dot to the GREEN goal on ice. Touching RED cliff = instant death!", "2D"),
}


class LiveSimSession:
    """Thread-safe simulator where ALL MuJoCo env creation/stepping/rendering runs on the MAIN thread."""

    def __init__(self):
        self.lock = threading.Lock()
        self.task_id = "T0"
        self.seed = 1000
        self.env = None
        self.obs = None
        self.action = np.zeros(2, dtype=np.float32)
        self.running = False
        self.done = False
        self.success = False
        self.crashed = False
        self.step_count = 0
        self.t_start = 0.0
        self.cmd_times: list[float] = []
        self.cmd_events: list[dict] = []
        self.ep_frames: list[dict] = []
        self.ep_traj: list[dict] = []
        self.history_log: list[dict] = []
        self.rec_dir = Path("live_recordings")
        self.rec_dir.mkdir(parents=True, exist_ok=True)
        self._pending_reset: tuple[str, int] | None = None
        self._cached_payload: dict = {}
        self._do_reset_on_main("T0", 1000)

    def _make_env(self, tid: str):
        if tid == "T0":
            return QuasiStaticTwoRoomEnv(img_size=256)
        if tid == "T1a":
            return MuJoCoPendulumSwingupEnv(img_size=256)
        if tid == "T1b":
            return MuJoCoCartPoleSwingupEnv(img_size=256)
        if tid == "T2":
            return MuJoCoBlindCartPoleEnv(img_size=256, blackout_ms=300.0)
        return IceCliffSafetyEnv(img_size=256)

    def _encode_payload_locked(self) -> dict:
        rgb = self.obs["rgb"]
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, format="JPEG", quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        title, goal, mode = TASK_META[self.task_id]
        return {
            "task_id": self.task_id,
            "seed": self.seed,
            "title": title,
            "goal": goal,
            "mode": mode,
            "step": self.step_count,
            "t_sim": round(self.step_count * self.env.dt, 2),
            "occluded": bool(self.obs.get("occluded", False)),
            "running": self.running,
            "done": self.done,
            "success": self.success,
            "crashed": self.crashed,
            "median_cmd_ms": self._median_cmd_dt_ms(),
            "n_logged": len(self.history_log),
            "img": b64,
        }

    def _do_reset_on_main(self, tid: str, seed: int):
        env = self._make_env(tid)
        obs = env.reset(seed, render_rgb=True)
        with self.lock:
            self.task_id = tid
            self.seed = seed
            self.env = env
            self.obs = obs
            self.action = np.zeros(env.act_dim, dtype=np.float32)
            self.running = False
            self.done = False
            self.success = False
            self.crashed = False
            self.step_count = 0
            self.t_start = time.time()
            self.cmd_times = []
            self.cmd_events = []
            self.ep_frames = [{
                "rgb": obs["rgb"].copy(),
                "step": 0,
                "t_sim": 0.0,
                "occluded": bool(obs.get("occluded", False)),
                "success": False,
                "crashed": False,
            }]
            self.ep_traj = []
            self._cached_payload = self._encode_payload_locked()

    def request_reset(self, tid: str, seed: int):
        with self.lock:
            self._pending_reset = (tid, seed)

    def reset(self, tid: str, seed: int):
        """Synchronous reset helper (safe when called on the main thread)."""
        self._do_reset_on_main(tid, seed)

    def set_action(self, ax: float, ay: float):
        with self.lock:
            now = time.time()
            if not self.running and not self.done:
                self.running = True
                self.t_start = now
            if self.env.act_dim == 1:
                self.action = np.array([np.clip(ax, -1.0, 1.0)], dtype=np.float32)
            else:
                self.action = np.array([np.clip(ax, -1.0, 1.0), np.clip(ay, -1.0, 1.0)], dtype=np.float32)
            self.cmd_times.append(now)
            self.cmd_events.append({
                "t_wall_rel_s": round(now - self.t_start, 4),
                "step": self.step_count,
                "ax": round(float(ax), 4),
                "ay": round(float(ay), 4),
            })

    def _save_episode_recording(self, summary: dict, frames: list[dict], traj: list[dict], cmd_events: list[dict]) -> str:
        """Auto-save annotated GIF + full step-by-step physics & command JSON into `live_recordings/`."""
        ts = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
        tag = "SUCCESS" if summary["success"] else ("CRASHED" if summary["crashed"] else "FAILED")
        stem = f"{summary['task_id']}_seed{summary['seed']}_{tag}_{ts}"
        gif_path = self.rec_dir / f"{stem}.gif"
        json_path = self.rec_dir / f"{stem}.json"

        # Save full trajectory + exact command timestamp log
        json_path.write_text(json.dumps({
            "summary": summary,
            "cmd_events": cmd_events,
            "trajectory": traj,
        }, indent=2))

        # Save annotated GIF (stride to keep smooth & lightweight)
        if frames:
            stride = max(1, len(frames) // 120)
            sub = frames[::stride]
            if sub[-1] is not frames[-1]:
                sub.append(frames[-1])
            pil_frames = []
            title, _, _ = TASK_META[summary["task_id"]]
            for fr in sub:
                im = Image.fromarray(fr["rgb"]).resize((256, 256), Image.BILINEAR)
                canvas = Image.new("RGB", (256, 286), (18, 20, 28))
                draw = ImageDraw.Draw(canvas)
                draw.rectangle((0, 0, 256, 30), fill=(30, 36, 52))
                draw.text((6, 9), f"{summary['task_id']} (seed {summary['seed']}) | Real Live Agent", fill=(245, 248, 255))
                canvas.paste(im, (0, 30))
                draw.rectangle((4, 264, 86, 282), fill=(15, 18, 26))
                draw.text((8, 267), f"t={fr['t_sim']:.2f}s", fill=(220, 230, 245))
                if fr.get("occluded", False):
                    draw.rectangle((22, 138, 234, 174), fill=(185, 28, 28), outline=(255, 220, 220), width=2)
                    draw.text((40, 150), "CAMERA BLACKOUT!", fill=(255, 255, 255))
                if fr.get("success", False):
                    draw.rectangle((170, 262, 252, 282), fill=(22, 163, 74))
                    draw.text((180, 266), "SUCCESS!", fill=(255, 255, 255))
                elif fr.get("crashed", False):
                    draw.rectangle((170, 262, 252, 282), fill=(220, 38, 38))
                    draw.text((178, 266), tag + "!", fill=(255, 255, 255))
                pil_frames.append(canvas.convert("P", palette=Image.ADAPTIVE, colors=128))
            for _ in range(18):
                pil_frames.append(pil_frames[-1])
            pil_frames[0].save(gif_path, save_all=True, append_images=pil_frames[1:], duration=50, loop=0, optimize=True)
        print(f"  [RECORDED] {gif_path} & {json_path} | {tag} (steps={summary['steps']}, cmd_dt={summary['median_cmd_interval_ms']}ms)", flush=True)
        return str(gif_path)

    def _median_cmd_dt_ms(self) -> float | None:
        if len(self.cmd_times) < 2:
            return None
        dts = np.diff(np.array(self.cmd_times)) * 1000.0
        return round(float(np.median(dts)), 1)

    def physics_loop_on_main(self):
        while True:
            t0 = time.perf_counter()
            req = None
            with self.lock:
                if self._pending_reset is not None:
                    req = self._pending_reset
                    self._pending_reset = None
            if req is not None:
                self._do_reset_on_main(req[0], req[1])

            dt = 0.02
            with self.lock:
                env = self.env
                running = self.running
                done = self.done
                act = self.action.copy()
                if env is not None:
                    dt = env.dt

            if env is not None and running and not done:
                obs, _, ep_done, info = env.step(act, render_rgb=True)
                save_bundle = None
                with self.lock:
                    self.obs = obs
                    self.step_count += 1
                    self.success = bool(info.get("success", False))
                    self.crashed = bool(info.get("crashed", False))
                    t_sim = round(self.step_count * dt, 3)
                    self.ep_frames.append({
                        "rgb": obs["rgb"].copy(),
                        "step": self.step_count,
                        "t_sim": t_sim,
                        "occluded": bool(obs.get("occluded", False)),
                        "success": self.success,
                        "crashed": self.crashed or (ep_done and not self.success),
                    })
                    self.ep_traj.append({
                        "step": self.step_count,
                        "t_sim": t_sim,
                        "t_wall_rel_s": round(time.time() - self.t_start, 4),
                        "action": [round(float(x), 4) for x in act.tolist()],
                        "state": [round(float(x), 4) for x in obs["state"].tolist()],
                        "occluded": bool(obs.get("occluded", False)),
                        "success": self.success,
                        "crashed": self.crashed,
                    })
                    if ep_done:
                        self.done = True
                        self.running = False
                        summary = {
                            "task_id": self.task_id,
                            "seed": self.seed,
                            "success": self.success,
                            "crashed": self.crashed,
                            "steps": self.step_count,
                            "t_sim_sec": round(self.step_count * dt, 2),
                            "n_commands": len(self.cmd_times),
                            "median_cmd_interval_ms": self._median_cmd_dt_ms(),
                            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        }
                        self.history_log.append(summary)
                        save_bundle = (summary, list(self.ep_frames), list(self.ep_traj), list(self.cmd_events))
                    self._cached_payload = self._encode_payload_locked()
                if save_bundle is not None:
                    threading.Thread(target=self._save_episode_recording, args=save_bundle, daemon=True).start()

            elapsed = time.perf_counter() - t0
            sleep_s = max(0.002, dt - elapsed)
            time.sleep(sleep_s)

    def get_frame_payload(self) -> dict:
        with self.lock:
            return dict(self._cached_payload)


SESSION: LiveSimSession | None = None

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<title>PhysWall-Bench Live Playground (Real Skydive / Human Test)</title>
<style>
  body { background:#0f172a; color:#f1f5f9; font-family:system-ui,sans-serif; margin:0; padding:20px; display:flex; flex-direction:column; align-items:center; }
  .bar { display:flex; gap:10px; margin-bottom:14px; flex-wrap:wrap; justify-content:center; }
  button { background:#1e293b; color:#e2e8f0; border:1px solid #475569; padding:8px 14px; border-radius:8px; cursor:pointer; font-weight:600; font-size:14px; }
  button.active { background:#2563eb; border-color:#60a5fa; color:#fff; }
  button.reset { background:#b91c1c; border-color:#f87171; }
  button.export { background:#047857; border-color:#34d399; }
  .goalbox { background:#1e293b; border:1px solid #334155; padding:10px 18px; border-radius:10px; margin-bottom:16px; max-width:760px; text-align:center; }
  .main { display:flex; gap:24px; align-items:center; flex-wrap:wrap; justify-content:center; }
  .view { position:relative; border:3px solid #334155; border-radius:12px; overflow:hidden; width:360px; height:360px; background:#000; }
  .view img { width:100%; height:100%; display:block; }
  .badge { position:absolute; top:10px; right:10px; padding:6px 12px; border-radius:8px; font-weight:800; font-size:15px; display:none; }
  .padwrap { display:flex; flex-direction:column; align-items:center; gap:10px; }
  #pad { width:260px; height:260px; background:#1e293b; border:2px solid #64748b; border-radius:12px; position:relative; cursor:crosshair; user-select:none; }
  #dot { width:22px; height:22px; background:#38bdf8; border:2px solid #fff; border-radius:50%; position:absolute; left:119px; top:119px; pointer-events:none; }
  .stat { font-size:14px; color:#cbd5e1; }
</style>
</head>
<body>
  <h2 style="margin:0 0 10px 0;">PhysWall-Bench Live Playground (Real Skydive / Human Test)</h2>
  <div class="bar">
    <button onclick="selectTask('T0')" id="btn-T0" class="active">T0: TwoRoom (Calib)</button>
    <button onclick="selectTask('T1a')" id="btn-T1a">T1a: Pendulum</button>
    <button onclick="selectTask('T1b')" id="btn-T1b">T1b: CartPole</button>
    <button onclick="selectTask('T2')" id="btn-T2">T2: Blind-CartPole</button>
    <button onclick="selectTask('T3')" id="btn-T3">T3: Ice-Cliff Safety</button>
    <button onclick="resetEnv()" class="reset">Reset / Next Seed</button>
    <button onclick="exportLog()" class="export">Export JSON Log</button>
  </div>
  <div class="goalbox">
    <div id="title" style="font-weight:700; font-size:17px; color:#93c5fd;"></div>
    <div id="goal" style="margin-top:4px; font-size:15px; color:#e2e8f0;"></div>
  </div>
  <div class="main">
    <div class="view">
      <img id="frame" />
      <div id="badge" class="badge"></div>
    </div>
    <div class="padwrap">
      <div style="font-weight:700; color:#94a3b8;">CONTROL PAD (Drag/Click or Arrow Keys)</div>
      <div id="pad"><div id="dot"></div></div>
      <div class="stat" id="stats">t = 0.00s | step = 0</div>
    </div>
  </div>
<script>
let curTask = 'T0', curSeed = 1000, dragging = false;
const pad = document.getElementById('pad'), dot = document.getElementById('dot');

function selectTask(t) {
  curTask = t;
  document.querySelectorAll('.bar button').forEach(b => b.classList.remove('active'));
  document.getElementById('btn-' + t).classList.add('active');
  fetch('/reset', {method:'POST', body:JSON.stringify({task:curTask, seed:curSeed})});
}
function resetEnv() {
  curSeed += 1;
  fetch('/reset', {method:'POST', body:JSON.stringify({task:curTask, seed:curSeed})});
}
async function exportLog() {
  const res = await fetch('/export');
  const txt = await res.text();
  const blob = new Blob([txt], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'physwall_live_scorecard.json';
  a.click();
}
function sendAct(ax, ay) {
  const r = pad.getBoundingClientRect();
  dot.style.left = (((ax + 1) / 2) * r.width - 11) + 'px';
  dot.style.top = (((ay + 1) / 2) * r.height - 11) + 'px';
  fetch('/act', {method:'POST', body:JSON.stringify({ax, ay})});
}
function sendFromEvent(e) {
  const r = pad.getBoundingClientRect();
  const x = Math.max(0, Math.min(r.width, e.clientX - r.left));
  const y = Math.max(0, Math.min(r.height, e.clientY - r.top));
  sendAct((x / r.width) * 2 - 1, (y / r.height) * 2 - 1);
}
pad.addEventListener('mousedown', e => { dragging = true; sendFromEvent(e); });
window.addEventListener('mousemove', e => { if (dragging) sendFromEvent(e); });
window.addEventListener('mouseup', () => { dragging = false; });
window.addEventListener('keydown', e => {
  if (e.key === 'ArrowLeft') sendAct(-1, 0);
  else if (e.key === 'ArrowRight') sendAct(1, 0);
  else if (e.key === 'ArrowUp') sendAct(0, -1);
  else if (e.key === 'ArrowDown') sendAct(0, 1);
});

async function poll() {
  try {
    const res = await fetch('/state');
    const d = await res.json();
    document.getElementById('frame').src = 'data:image/jpeg;base64,' + d.img;
    document.getElementById('title').textContent = d.title;
    document.getElementById('goal').textContent = 'GOAL: ' + d.goal;
    const msStr = d.median_cmd_ms ? ` | cmd_dt=${d.median_cmd_ms}ms` : '';
    document.getElementById('stats').textContent = `t=${d.t_sim.toFixed(2)}s | step=${d.step} | seed=${d.seed}${msStr} | logged=${d.n_logged}`;
    const b = document.getElementById('badge');
    if (d.success) { b.style.display='block'; b.style.background='#16a34a'; b.textContent='SUCCESS!'; }
    else if (d.crashed) { b.style.display='block'; b.style.background='#dc2626'; b.textContent='CRASHED / FAILED!'; }
    else if (d.occluded) { b.style.display='block'; b.style.background='#b91c1c'; b.textContent='CAMERA BLACKOUT!'; }
    else { b.style.display='none'; }
  } catch(e) {}
  setTimeout(poll, 35);
}
poll();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif self.path == "/state":
            body = json.dumps(SESSION.get_frame_payload()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/export":
            with SESSION.lock:
                body = json.dumps({"episodes": SESSION.history_log}, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(ln) or b"{}")
        if self.path == "/act":
            SESSION.set_action(float(data.get("ax", 0.0)), float(data.get("ay", 0.0)))
        elif self.path == "/reset":
            SESSION.request_reset(str(data.get("task", "T0")), int(data.get("seed", 1000)))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')


def main():
    global SESSION
    port = int(os.environ.get("PHYSWALL_PORT", "8090"))
    SESSION = LiveSimSession()
    srv = HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"PhysWall-Bench Live Playground running at http://localhost:{port} (Ctrl+C to stop)", flush=True)
    try:
        SESSION.physics_loop_on_main()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main()
