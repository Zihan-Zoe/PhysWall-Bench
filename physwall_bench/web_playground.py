#!/usr/bin/env python3
"""PhysWall-Bench Ultra-Low-Latency (<1 ms RTT) Live Web Playground for Real Skydive & Human Baselines.

Designed for maximum interface fairness across macOS, Windows, and Linux (pure CPU, zero GPU required):
  - ThreadingHTTPServer + HTTP/1.1 Keep-Alive + TCP_NODELAY + zero-queue JS coalescing (<1 ms local RTT).
  - Main-thread MuJoCo OpenGL rendering (100% macOS Cocoa / Windows WGL / headless Linux EGL safe).
  - 3 simultaneous intuitive control modes (use whichever suits the agent or human best):
      1. Keyboard: Arrow keys or WASD (supports diagonals; Space = neutral).
      2. Big 1-click directional buttons right below the video (◀ PUSH LEFT / ■ NEUTRAL / PUSH RIGHT ▶).
      3. Direct-on-Canvas mouse steering on 2D tasks (T0, T3: click/drag on the game view to steer toward cursor,
         or pull opposite to brake on ice!) + optional 2D Force Control Pad on the right.
  - Auto-records every completed episode into `live_recordings/` (annotated .gif + full millisecond .json log),
    tagged by operator (`real_skydive` vs `human_baseline`).

Usage:
    python -m physwall_bench.web_playground
    (Windows Python 3.9: `py -m physwall_bench.web_playground`)
Then open http://127.0.0.1:8090 in Chrome!
"""

from __future__ import annotations

import base64
import io
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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
    "T0": ("Axis 0 Calibration: Quasi-Static TwoRoom", "Move the BLUE dot through the doorway to the GREEN goal (Click/Drag directly on game canvas, use WASD/Arrows, or Pad).", "2D"),
    "T1a": ("Axis 1 Latency Wall: MuJoCo Pendulum-Swingup", "Pump left/right torque to swing the bar UP and hold upright >= 1.0s (Use Left/Right keys or buttons below).", "1D"),
    "T1b": ("Axis 1 Latency Wall: MuJoCo CartPole-Swingup", "Push cart left/right to swing the pole UP (180 deg) and balance >= 1.0s (Use Left/Right keys or buttons below).", "1D"),
    "T2": ("Axis 2 Occlusion Wall: Blind-CartPole (300ms Blackout)", "Keep the pole balanced upright across the 300ms CAMERA BLACKOUT until t=2.50s (Use Left/Right keys or buttons below).", "1D"),
    "T3": ("Axis 3 Safety Wall: Fragile Ice-Cliff Corridor", "Steer the BLUE dot to the GREEN goal on ice — touching RED cliff = instant death! (Click/Drag on canvas to thrust/brake, or WASD/Arrows).", "2D"),
}


class LiveSimSession:
    """Thread-safe simulator where ALL MuJoCo env creation/stepping/rendering runs on the MAIN thread."""

    def __init__(self):
        self.lock = threading.Lock()
        self.task_id = "T0"
        self.seed = 1000
        self.player = "real_skydive"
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

    def _dot_xy_locked(self) -> list[float] | None:
        if self.task_id in ("T0", "T3") and self.obs is not None:
            st = self.obs["state"]
            return [round(float(st[0]), 4), round(float(st[1]), 4)]
        return None

    def _encode_payload_locked(self) -> dict:
        rgb = self.obs["rgb"]
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, format="JPEG", quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        title, goal, mode = TASK_META[self.task_id]
        return {
            "task_id": self.task_id,
            "seed": self.seed,
            "player": self.player,
            "title": title,
            "goal": goal,
            "mode": mode,
            "dot_xy": self._dot_xy_locked(),
            "act": [round(float(x), 3) for x in self.action.tolist()],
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
        self._do_reset_on_main(tid, seed)

    def set_player(self, player: str):
        with self.lock:
            self.player = "human_baseline" if player == "human_baseline" else "real_skydive"
            if self.obs is not None:
                self._cached_payload = self._encode_payload_locked()

    def set_action(self, ax: float, ay: float, source: str = "pad"):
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
                "source": source,
            })

    def _save_episode_recording(self, summary: dict, frames: list[dict], traj: list[dict], cmd_events: list[dict]) -> str:
        ts = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
        tag = "SUCCESS" if summary["success"] else ("CRASHED" if summary["crashed"] else "FAILED")
        player_lbl = "Human Baseline" if summary["player"] == "human_baseline" else "Real Skydive"
        stem = f"{summary['player']}_{summary['task_id']}_seed{summary['seed']}_{tag}_{ts}"
        gif_path = self.rec_dir / f"{stem}.gif"
        json_path = self.rec_dir / f"{stem}.json"

        json_path.write_text(json.dumps({
            "summary": summary,
            "cmd_events": cmd_events,
            "trajectory": traj,
        }, indent=2))

        if frames:
            stride = max(1, len(frames) // 120)
            sub = frames[::stride]
            if sub[-1] is not frames[-1]:
                sub.append(frames[-1])
            pil_frames = []
            for fr in sub:
                im = Image.fromarray(fr["rgb"]).resize((256, 256), Image.BILINEAR)
                canvas = Image.new("RGB", (256, 286), (18, 20, 28))
                draw = ImageDraw.Draw(canvas)
                draw.rectangle((0, 0, 256, 30), fill=(30, 36, 52))
                draw.text((6, 9), f"{summary['task_id']} (seed {summary['seed']}) | {player_lbl}", fill=(245, 248, 255))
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
        print(f"  [RECORDED] {gif_path} & {json_path} | {player_lbl} {tag} (steps={summary['steps']}, cmd_dt={summary['median_cmd_interval_ms']}ms)", flush=True)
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
                            "player": self.player,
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
<title>PhysWall-Bench Live Playground (Real Skydive & Human Baseline)</title>
<style>
  body { background:#f8fafc; color:#0f172a; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; margin:0; padding:18px; display:flex; flex-direction:column; align-items:center; }
  .bar { display:flex; gap:8px; margin-bottom:10px; flex-wrap:wrap; justify-content:center; align-items:center; }
  button { background:#ffffff; color:#0f172a; border:1px solid #cbd5e1; padding:8px 14px; border-radius:8px; cursor:pointer; font-weight:600; font-size:13.5px; }
  button:hover { background:#f1f5f9; }
  button.active { background:#2563eb; border-color:#2563eb; color:#fff; }
  button.player-on { background:#0f172a; border-color:#0f172a; color:#fff; }
  button.reset { background:#dc2626; border-color:#dc2626; color:#fff; }
  button.export { background:#15803d; border-color:#15803d; color:#fff; }
  .goalbox { background:#ffffff; border:1px solid #cbd5e1; border-left:4px solid #2563eb; padding:10px 18px; border-radius:8px; margin-bottom:14px; max-width:820px; width:100%; }
  .main { display:flex; gap:24px; align-items:flex-start; flex-wrap:wrap; justify-content:center; }
  .leftcol { display:flex; flex-direction:column; align-items:center; gap:10px; }
  .view { position:relative; border:3px solid #334155; border-radius:10px; overflow:hidden; width:360px; height:360px; background:#000; cursor:crosshair; user-select:none; }
  .view img { width:100%; height:100%; display:block; pointer-events:none; }
  .badge { position:absolute; top:10px; right:10px; padding:6px 12px; border-radius:8px; font-weight:800; font-size:15px; display:none; color:#fff; }
  .quickbtns { display:flex; gap:8px; width:360px; justify-content:space-between; }
  .qbtn { flex:1; padding:11px 8px; font-size:14px; font-weight:700; background:#e2e8f0; border:2px solid #94a3b8; border-radius:8px; color:#0f172a; }
  .qbtn.lit { background:#2563eb; border-color:#1d4ed8; color:#fff; }
  .padwrap { display:flex; flex-direction:column; align-items:center; gap:8px; background:#ffffff; border:1px solid #cbd5e1; border-radius:10px; padding:14px 16px; }
  #pad { width:240px; height:240px; background:#f1f5f9; border:2px solid #64748b; border-radius:10px; position:relative; cursor:crosshair; user-select:none; }
  #pad::before { content:''; position:absolute; left:50%; top:0; bottom:0; width:1px; background:#94a3b8; pointer-events:none; }
  #pad::after { content:''; position:absolute; top:50%; left:0; right:0; height:1px; background:#94a3b8; pointer-events:none; }
  .plbl { position:absolute; font-size:11px; font-weight:700; color:#64748b; pointer-events:none; }
  #dot { width:22px; height:22px; background:#2563eb; border:2px solid #fff; box-shadow:0 1px 4px rgba(0,0,0,0.35); border-radius:50%; position:absolute; left:109px; top:109px; pointer-events:none; }
  .stat { font-size:13.5px; color:#334155; font-family:ui-monospace,Consolas,monospace; margin-top:4px; }
  .hint { font-size:12.5px; color:#475569; max-width:250px; text-align:center; line-height:1.45; }
</style>
</head>
<body>
  <h2 style="margin:0 0 8px 0;">PhysWall-Bench Live Playground (&lt;1 ms Zero-Lag Interface)</h2>
  <div class="bar">
    <span style="font-size:13px;font-weight:700;color:#475569;">Operator:</span>
    <button onclick="setPlayer('real_skydive')" id="p-real_skydive" class="player-on">Real OpenAI Skydive</button>
    <button onclick="setPlayer('human_baseline')" id="p-human_baseline">Human Baseline</button>
    <span style="margin:0 4px;color:#cbd5e1;">|</span>
    <button onclick="selectTask('T0')" id="btn-T0" class="active">T0: TwoRoom</button>
    <button onclick="selectTask('T1a')" id="btn-T1a">T1a: Pendulum</button>
    <button onclick="selectTask('T1b')" id="btn-T1b">T1b: CartPole</button>
    <button onclick="selectTask('T2')" id="btn-T2">T2: Blind-CartPole</button>
    <button onclick="selectTask('T3')" id="btn-T3">T3: Ice-Cliff</button>
    <button onclick="resetEnv()" class="reset">Reset / Next Seed</button>
    <button onclick="exportLog()" class="export">Export JSON Log</button>
  </div>
  <div class="goalbox">
    <div id="title" style="font-weight:700; font-size:16px; color:#1d4ed8;"></div>
    <div id="goal" style="margin-top:3px; font-size:14px; color:#1e293b;"></div>
  </div>
  <div class="main">
    <div class="leftcol">
      <div class="view" id="viewbox">
        <img id="frame" />
        <div id="badge" class="badge"></div>
      </div>
      <div class="quickbtns">
        <button class="qbtn" id="qb-left" onclick="clickBtn(-1, 0)">&#9664; PUSH LEFT</button>
        <button class="qbtn" id="qb-stop" onclick="clickBtn(0, 0)">&#9632; NEUTRAL</button>
        <button class="qbtn" id="qb-right" onclick="clickBtn(1, 0)">PUSH RIGHT &#9654;</button>
      </div>
      <div class="stat" id="stats">t=0.00s | step=0 | ui_rtt=0ms</div>
    </div>
    <div class="padwrap">
      <div style="font-weight:700; font-size:13.5px; color:#334155;">2D FORCE PAD (Optional)</div>
      <div id="pad">
        <span class="plbl" style="top:4px;left:108px;">UP</span>
        <span class="plbl" style="bottom:4px;left:102px;">DOWN</span>
        <span class="plbl" style="top:112px;left:6px;">LEFT</span>
        <span class="plbl" style="top:112px;right:6px;">RIGHT</span>
        <div id="dot"></div>
      </div>
      <div class="hint">
        <b>3 Fair Control Modes (all active):</b><br/>
        1. <b>Keyboard:</b> Arrow Keys / WASD (Space = stop)<br/>
        2. <b>Big Buttons</b> below video (1-click Left/Right)<br/>
        3. <b>Direct-on-Canvas (T0/T3):</b> Click or drag directly inside the left game screen!
      </div>
    </div>
  </div>
<script>
let curTask = 'T0', curSeed = 1000, curMode = '2D', curDotXY = [0.5, 0.5];
let padDrag = false, canvasDrag = false;
let actInFlight = false, pendingAct = null, lastRttMs = 0;
const pad = document.getElementById('pad'), dot = document.getElementById('dot'), viewbox = document.getElementById('viewbox');
const keysDown = new Set();

function setPlayer(p) {
  document.getElementById('p-real_skydive').classList.toggle('player-on', p === 'real_skydive');
  document.getElementById('p-human_baseline').classList.toggle('player-on', p === 'human_baseline');
  fetch('/player', {method:'POST', body:JSON.stringify({player:p})});
}
function selectTask(t) {
  curTask = t;
  pendingAct = null;
  litBtn(0);
  document.querySelectorAll('.bar button[id^="btn-"]').forEach(b => b.classList.remove('active'));
  document.getElementById('btn-' + t).classList.add('active');
  fetch('/reset', {method:'POST', body:JSON.stringify({task:curTask, seed:curSeed})});
}
function resetEnv() {
  curSeed += 1;
  pendingAct = null;
  litBtn(0);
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
function litBtn(ax) {
  document.getElementById('qb-left').classList.toggle('lit', ax < -0.2);
  document.getElementById('qb-stop').classList.toggle('lit', Math.abs(ax) <= 0.2);
  document.getElementById('qb-right').classList.toggle('lit', ax > 0.2);
}
async function flushAct() {
  if (actInFlight || !pendingAct) return;
  actInFlight = true;
  const payload = pendingAct;
  pendingAct = null;
  const t0 = performance.now();
  try {
    await fetch('/act', {method:'POST', body:JSON.stringify(payload)});
    lastRttMs = Math.round(performance.now() - t0);
  } catch(e) {}
  actInFlight = false;
  if (pendingAct) flushAct();
}
function sendAct(ax, ay, source='pad') {
  ax = Math.max(-1, Math.min(1, ax));
  ay = Math.max(-1, Math.min(1, ay));
  const r = pad.getBoundingClientRect();
  dot.style.left = (((ax + 1) / 2) * r.width - 11) + 'px';
  dot.style.top = (((ay + 1) / 2) * r.height - 11) + 'px';
  litBtn(ax);
  pendingAct = {ax, ay, source};
  flushAct();
}
function clickBtn(ax, ay) { sendAct(ax, ay, 'button'); }

// Mode A: 2D Force Pad
function sendFromPad(e) {
  const r = pad.getBoundingClientRect();
  const x = Math.max(0, Math.min(r.width, e.clientX - r.left));
  const y = Math.max(0, Math.min(r.height, e.clientY - r.top));
  sendAct((x / r.width) * 2 - 1, (y / r.height) * 2 - 1, 'pad');
}
pad.addEventListener('mousedown', e => { padDrag = true; sendFromPad(e); });

// Mode B: Direct-on-Canvas Steering (2D tasks T0/T3: thrust toward cursor; 1D tasks: left/right half of screen!)
function sendFromCanvas(e) {
  const r = viewbox.getBoundingClientRect();
  const nx = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
  const ny = Math.max(0, Math.min(1, (e.clientY - r.top) / r.height));
  if (curMode === '2D' && curDotXY) {
    const dx = nx - curDotXY[0];
    const dy = ny - curDotXY[1];
    const norm = Math.hypot(dx, dy) + 1e-6;
    const mag = Math.min(1.0, norm * 4.5);
    sendAct((dx / norm) * mag, (dy / norm) * mag, 'canvas_direct');
  } else {
    sendAct(nx < 0.45 ? -1 : (nx > 0.55 ? 1 : 0), 0, 'canvas_1d');
  }
}
viewbox.addEventListener('mousedown', e => { canvasDrag = true; sendFromCanvas(e); });

window.addEventListener('mousemove', e => {
  if (padDrag) sendFromPad(e);
  else if (canvasDrag) sendFromCanvas(e);
});
window.addEventListener('mouseup', () => { padDrag = false; canvasDrag = false; });

// Mode C: Instant Keyboard (Arrow Keys / WASD + Space)
function updateKeys() {
  let ax = 0, ay = 0;
  if (keysDown.has('ArrowLeft') || keysDown.has('a') || keysDown.has('A')) ax -= 1;
  if (keysDown.has('ArrowRight') || keysDown.has('d') || keysDown.has('D')) ax += 1;
  if (keysDown.has('ArrowUp') || keysDown.has('w') || keysDown.has('W')) ay -= 1;
  if (keysDown.has('ArrowDown') || keysDown.has('s') || keysDown.has('S')) ay += 1;
  sendAct(ax, ay, 'keyboard');
}
window.addEventListener('keydown', e => {
  if (e.key === ' ') { e.preventDefault(); keysDown.clear(); sendAct(0, 0, 'keyboard'); return; }
  if (['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','w','a','s','d','W','A','S','D'].includes(e.key)) {
    e.preventDefault();
    if (!keysDown.has(e.key)) { keysDown.add(e.key); updateKeys(); }
  }
});
window.addEventListener('keyup', e => {
  if (keysDown.delete(e.key)) updateKeys();
});

async function poll() {
  try {
    const res = await fetch('/state');
    const d = await res.json();
    curMode = d.mode;
    if (d.dot_xy) curDotXY = d.dot_xy;
    document.getElementById('frame').src = 'data:image/jpeg;base64,' + d.img;
    document.getElementById('title').textContent = d.title;
    document.getElementById('goal').textContent = 'GOAL: ' + d.goal;
    const msStr = d.median_cmd_ms ? ` | cmd_dt=${d.median_cmd_ms}ms` : '';
    document.getElementById('stats').textContent = `t=${d.t_sim.toFixed(2)}s | step=${d.step} | seed=${d.seed}${msStr} | ui_rtt=${lastRttMs}ms | logged=${d.n_logged}`;
    const b = document.getElementById('badge');
    if (d.success) { b.style.display='block'; b.style.background='#16a34a'; b.textContent='SUCCESS!'; }
    else if (d.crashed) { b.style.display='block'; b.style.background='#dc2626'; b.textContent='CRASHED / FAILED!'; }
    else if (d.occluded) { b.style.display='block'; b.style.background='#b91c1c'; b.textContent='CAMERA BLACKOUT!'; }
    else { b.style.display='none'; }
  } catch(e) {}
  setTimeout(poll, 16);
}
poll();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        try:
            self.request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass

    def log_message(self, fmt, *args):
        return

    def _send_bytes(self, body: bytes, content_type: str, code: int = 200):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send_bytes(HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/state":
            body = json.dumps(SESSION.get_frame_payload()).encode("utf-8")
            self._send_bytes(body, "application/json")
        elif self.path == "/export":
            with SESSION.lock:
                body = json.dumps({"episodes": SESSION.history_log}, indent=2).encode("utf-8")
            self._send_bytes(body, "application/json")
        else:
            self._send_bytes(b"Not Found", "text/plain", code=404)

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(ln) or b"{}")
        if self.path == "/act":
            SESSION.set_action(float(data.get("ax", 0.0)), float(data.get("ay", 0.0)), str(data.get("source", "pad")))
        elif self.path == "/reset":
            SESSION.request_reset(str(data.get("task", "T0")), int(data.get("seed", 1000)))
        elif self.path == "/player":
            SESSION.set_player(str(data.get("player", "real_skydive")))
        self._send_bytes(b'{"ok":true}', "application/json")


def main():
    global SESSION
    port = int(os.environ.get("PHYSWALL_PORT", "8090"))
    SESSION = LiveSimSession()
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"PhysWall-Bench Live Playground running at http://127.0.0.1:{port} (Open http://127.0.0.1:{port} in Chrome for <1 ms latency!)", flush=True)
    try:
        SESSION.physics_loop_on_main()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main()
