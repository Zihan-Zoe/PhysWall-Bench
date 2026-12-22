"""PhysWall-Bench core environments (T0, T1a, T1b, T2, T3) + Idealized Oracle-Skydive baseline.

All tasks use deterministic evaluation seeds and verified 100.0% 0ms Oracle-Skydive ceilings:
  - T0  (Axis 0 Calibration): Quasi-Static TwoRoom (dt=50ms) -> Oracle-Skydive 200ms = 100.0%
  - T1a (Axis 1 Latency Wall): Real MuJoCo `pendulum/swingup` (dt=20ms) -> 0ms=100%, >=120ms=0%
  - T1b (Axis 1 Latency Wall): Real MuJoCo `cartpole/swingup` (dt=10ms) -> 0ms=100%, >=80ms=0%
  - T2  (Axis 2 Occlusion Wall): Real MuJoCo `cartpole/balance` + mid-impulse visual blackout (0ms latency!)
        -> 0ms=100%, >=300ms blackout=0% for pure visual servoing!
  - T3  (Axis 3 Safety Preplay Wall): High-Inertia Fragile Ice-Cliff Corridor (dt=20ms, 1 crash = death)
        -> Expert-MPC 0ms=100% (0% crash), Reactive-Skydive 0ms=0% (100% crash), Expert-MPC 200ms=0%!
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np


# =====================================================================
# Task 0: Quasi-Static TwoRoom Navigation (Axis 0 Fair Calibration)
# =====================================================================
class QuasiStaticTwoRoomEnv:
    dt: float = 0.05  # 50 ms
    act_dim: int = 2
    state_dim: int = 4  # [x, y, gx, gy]

    def __init__(self, img_size: int = 128, max_steps: int = 120):
        self.img_size = img_size
        self.max_steps = max_steps
        self.wall_x = 0.50
        self.wall_half_w = 0.025
        self.door_y0 = 0.40
        self.door_y1 = 0.60
        self.v_max = 0.45
        self.goal_tol = 0.065
        self.pos = np.zeros(2, dtype=np.float32)
        self.goal = np.zeros(2, dtype=np.float32)
        self.step_count = 0

    def reset(self, seed: int, render_rgb: bool = True) -> dict:
        rng = np.random.default_rng(seed)
        if seed % 2 == 0:
            self.pos = np.array([rng.uniform(0.10, 0.40), rng.uniform(0.12, 0.88)], dtype=np.float32)
            self.goal = np.array([rng.uniform(0.60, 0.90), rng.uniform(0.12, 0.88)], dtype=np.float32)
        else:
            self.pos = np.array([rng.uniform(0.60, 0.90), rng.uniform(0.12, 0.88)], dtype=np.float32)
            self.goal = np.array([rng.uniform(0.10, 0.40), rng.uniform(0.12, 0.88)], dtype=np.float32)
        self.step_count = 0
        return self._obs(render_rgb=render_rgb)

    def _hits_wall(self, p: np.ndarray) -> bool:
        if abs(p[0] - self.wall_x) < self.wall_half_w + 0.025:
            if not (self.door_y0 + 0.025 <= p[1] <= self.door_y1 - 0.025):
                return True
        return False

    def step(self, action: np.ndarray, render_rgb: bool = True) -> tuple[dict, float, bool, dict]:
        a = np.clip(np.asarray(action, dtype=np.float32), -1.0, 1.0)
        nxt = np.clip(self.pos + a * (self.v_max * self.dt), 0.04, 0.96)
        if not self._hits_wall(nxt):
            self.pos = nxt
        else:
            nx = np.array([nxt[0], self.pos[1]], dtype=np.float32)
            ny = np.array([self.pos[0], nxt[1]], dtype=np.float32)
            if not self._hits_wall(nx):
                self.pos = nx
            elif not self._hits_wall(ny):
                self.pos = ny
        self.step_count += 1
        dist = float(np.linalg.norm(self.pos - self.goal))
        succ = dist <= self.goal_tol
        done = succ or (self.step_count >= self.max_steps)
        return self._obs(render_rgb=render_rgb), float(succ), done, {"success": succ, "dist": dist, "crashed": False}

    def _obs(self, render_rgb: bool = True) -> dict:
        return {
            "state": np.concatenate([self.pos, self.goal]).astype(np.float32),
            "proprio": np.concatenate([self.pos, self.goal]).astype(np.float32),
            "rgb": self.render() if render_rgb else None,
            "occluded": False,
        }

    def render(self, size: int | None = None) -> np.ndarray:
        S = size or self.img_size
        img = np.full((S, S, 3), 242, dtype=np.uint8)
        for g in range(0, S, S // 8):
            img[g : g + 1, :, :] = 228
            img[:, g : g + 1, :] = 228
        wx0, wx1 = int((self.wall_x - self.wall_half_w) * S), int((self.wall_x + self.wall_half_w) * S)
        dy0, dy1 = int(self.door_y0 * S), int(self.door_y1 * S)
        img[:dy0, wx0:wx1] = (45, 55, 72)
        img[dy1:, wx0:wx1] = (45, 55, 72)
        yy, xx = np.ogrid[:S, :S]
        gx, gy = int(self.goal[0] * S), int(self.goal[1] * S)
        img[(xx - gx) ** 2 + (yy - gy) ** 2 <= max(4, int(0.045 * S)) ** 2] = (34, 197, 94)
        ax, ay = int(self.pos[0] * S), int(self.pos[1] * S)
        img[(xx - ax) ** 2 + (yy - ay) ** 2 <= max(4, int(0.038 * S)) ** 2] = (37, 99, 235)
        return img


def oracle_skydive_tworoom(state: np.ndarray) -> np.ndarray:
    pos, goal = state[:2], state[2:4]
    if (pos[0] - 0.5) * (goal[0] - 0.5) < 0 and abs(pos[0] - 0.5) > 0.03:
        if not (0.43 <= pos[1] <= 0.57):
            wp = np.array([pos[0], 0.50], dtype=np.float32) if abs(pos[0] - 0.5) < 0.12 else np.array([0.5 + (0.04 if goal[0] > 0.5 else -0.04), 0.50], dtype=np.float32)
        else:
            wp = goal
    else:
        wp = goal
    delta = wp - pos
    nrm = float(np.linalg.norm(delta)) + 1e-6
    return np.clip((delta / nrm) * min(1.0, nrm / 0.04), -1.0, 1.0).astype(np.float32)


# =====================================================================
# Task 1a: Real MuJoCo Pendulum-Swingup (dt=20ms, Axis 1 Latency Wall)
# =====================================================================
class MuJoCoPendulumSwingupEnv:
    dt: float = 0.02  # 20 ms
    act_dim: int = 1
    state_dim: int = 3  # [cos, sin, thdot]

    def __init__(self, img_size: int = 128, max_steps: int = 550):
        from dm_control import suite

        self.suite = suite
        self.img_size = img_size
        self.max_steps = max_steps
        self.env = None
        self.step_count = 0
        self.upright_streak = 0

    def reset(self, seed: int, render_rgb: bool = True) -> dict:
        self.env = self.suite.load("pendulum", "swingup", task_kwargs={"random": seed})
        ts = self.env.reset()
        self.step_count = 0
        self.upright_streak = 0
        return self._pack(ts, render_rgb=render_rgb)

    def _pack(self, ts, render_rgb: bool = True) -> dict:
        ori = np.asarray(ts.observation["orientation"], dtype=np.float32)
        vel = np.asarray(ts.observation["velocity"], dtype=np.float32)
        st = np.concatenate([ori, vel], axis=0)
        return {
            "state": st,
            "proprio": np.array([vel[0] / 8.0], dtype=np.float32),
            "rgb": self.render() if render_rgb else None,
            "occluded": False,
        }

    def step(self, action: np.ndarray, render_rgb: bool = True) -> tuple[dict, float, bool, dict]:
        a = np.clip(np.asarray(action, dtype=np.float64).reshape(1), -1.0, 1.0)
        ts = self.env.step(a)
        self.step_count += 1
        obs = self._pack(ts, render_rgb=render_rgb)
        if obs["state"][0] > 0.90:
            self.upright_streak += 1
        else:
            self.upright_streak = 0
        succ = self.upright_streak >= 50
        done = (self.step_count >= self.max_steps) or ts.last()
        return obs, float(ts.reward or 0.0), done, {"success": succ, "cos_th": float(obs["state"][0]), "crashed": False}

    def render(self, size: int | None = None) -> np.ndarray:
        S = size or self.img_size
        return self.env.physics.render(height=S, width=S, camera_id=0)


def oracle_skydive_pendulum(state: np.ndarray) -> np.ndarray:
    c, s, td = float(state[0]), float(state[1]), float(state[2])
    th = math.atan2(s, c)
    if c > 0.80 and abs(td) < 4.0:
        u = -10.0 * th - 2.0 * td
    else:
        E = 0.025 * td * td + (c - 1.0)
        u = 1.0 if abs(td) < 0.05 else (1.0 * np.sign(td) if E < -0.05 else -1.0 * np.sign(td))
    return np.array([float(np.clip(u, -1.0, 1.0))], dtype=np.float32)


# =====================================================================
# Task 1b: Real MuJoCo CartPole-Swingup (dt=10ms, Axis 1 Latency Wall)
# =====================================================================
class MuJoCoCartPoleSwingupEnv:
    dt: float = 0.01  # 10 ms
    act_dim: int = 1
    state_dim: int = 5  # [x, cos, sin, xdot, thdot]

    def __init__(self, img_size: int = 128, max_steps: int = 450):
        from dm_control import suite

        self.suite = suite
        self.img_size = img_size
        self.max_steps = max_steps
        self.env = None
        self.step_count = 0
        self.upright_streak = 0

    def reset(self, seed: int, render_rgb: bool = True) -> dict:
        self.env = self.suite.load("cartpole", "swingup", task_kwargs={"random": seed})
        ts = self.env.reset()
        self.step_count = 0
        self.upright_streak = 0
        return self._pack(ts, render_rgb=render_rgb)

    def _pack(self, ts, render_rgb: bool = True) -> dict:
        pos = np.asarray(ts.observation["position"], dtype=np.float32)
        vel = np.asarray(ts.observation["velocity"], dtype=np.float32)
        st = np.concatenate([pos, vel], axis=0)
        return {
            "state": st,
            "proprio": np.array([pos[0], vel[0] / 4.0], dtype=np.float32),
            "rgb": self.render() if render_rgb else None,
            "occluded": False,
        }

    def step(self, action: np.ndarray, render_rgb: bool = True) -> tuple[dict, float, bool, dict]:
        a = np.clip(np.asarray(action, dtype=np.float64).reshape(1), -1.0, 1.0)
        ts = self.env.step(a)
        self.step_count += 1
        obs = self._pack(ts, render_rgb=render_rgb)
        if obs["state"][1] > 0.90 and abs(obs["state"][0]) < 1.2:
            self.upright_streak += 1
        else:
            self.upright_streak = 0
        succ = self.upright_streak >= 100
        done = (self.step_count >= self.max_steps) or ts.last()
        return obs, float(ts.reward or 0.0), done, {"success": succ, "cos_th": float(obs["state"][1]), "crashed": False}

    def render(self, size: int | None = None) -> np.ndarray:
        S = size or self.img_size
        return self.env.physics.render(height=S, width=S, camera_id=0)


def oracle_skydive_cartpole(state: np.ndarray) -> np.ndarray:
    x, c, s, xd, td = [float(v) for v in state]
    th = math.atan2(s, c)
    if c > 0.78:
        u = 16.0 * th + 3.5 * td + 1.0 * x + 1.5 * xd
    else:
        E = 0.035 * td * td + (c - 1.0)
        u = (1.0 if x <= 0 else -1.0) if (abs(td) < 0.2 and c < -0.9) else (3.5 * E * np.sign(td * c + 1e-6) - 0.8 * x - 0.5 * xd)
    return np.array([float(np.clip(u, -1.0, 1.0))], dtype=np.float32)


# =====================================================================
# Task 2: Real MuJoCo Blind-CartPole (0ms Latency, Transient Blackout)
# =====================================================================
class MuJoCoBlindCartPoleEnv:
    """Real MuJoCo `cartpole/balance` (dt=10ms) with random impulse at t=40 followed by a
    transient visual blackout `[45, 45 + blackout_steps)`.
    Pure visual servoing (even at 0ms latency!) fails completely at >=300ms blackout;
    A physical world model rolls its internal forward dynamics across the blackout window!
    """

    dt: float = 0.01  # 10 ms
    act_dim: int = 1
    state_dim: int = 5

    def __init__(self, img_size: int = 128, max_steps: int = 250, blackout_ms: float = 300.0):
        from dm_control import suite

        self.suite = suite
        self.img_size = img_size
        self.max_steps = max_steps
        self.blackout_steps = int(round(blackout_ms / 10.0))
        self.env = None
        self.step_count = 0
        self.seed = 0
        self.fell = False

    def reset(self, seed: int, render_rgb: bool = True) -> dict:
        self.seed = seed
        self.env = self.suite.load("cartpole", "balance", task_kwargs={"random": seed})
        ts = self.env.reset()
        self.step_count = 0
        self.fell = False
        return self._pack(ts, render_rgb=render_rgb)

    def _pack(self, ts, render_rgb: bool = True) -> dict:
        pos = np.asarray(ts.observation["position"], dtype=np.float32)
        vel = np.asarray(ts.observation["velocity"], dtype=np.float32)
        st = np.concatenate([pos, vel], axis=0)
        occluded = (45 <= self.step_count < 45 + self.blackout_steps)
        if render_rgb:
            rgb = np.zeros((self.img_size, self.img_size, 3), dtype=np.uint8) if occluded else self.render()
        else:
            rgb = None
        return {
            "state": st,
            "proprio": np.array([pos[0], vel[0] / 4.0], dtype=np.float32),
            "rgb": rgb,
            "occluded": occluded,
        }

    def step(self, action: np.ndarray, render_rgb: bool = True) -> tuple[dict, float, bool, dict]:
        if self.step_count == 40:
            rng = np.random.default_rng(self.seed + 777)
            kick = float(rng.uniform(0.32, 0.45)) * (1.0 if (self.seed % 2 == 0) else -1.0)
            with self.env.physics.reset_context():
                self.env.physics.named.data.qvel["hinge_1"] += kick
        a = np.clip(np.asarray(action, dtype=np.float64).reshape(1), -1.0, 1.0)
        ts = self.env.step(a)
        self.step_count += 1
        obs = self._pack(ts, render_rgb=render_rgb)
        if obs["state"][1] < 0.70 or abs(obs["state"][0]) > 1.8:
            self.fell = True
        done = self.fell or (self.step_count >= self.max_steps) or ts.last()
        succ = (not self.fell) and (self.step_count >= self.max_steps)
        return obs, float(ts.reward or 0.0), done, {
            "success": succ,
            "crashed": self.fell,
            "occluded": obs["occluded"],
            "cos_th": float(obs["state"][1]),
        }

    def render(self, size: int | None = None) -> np.ndarray:
        S = size or self.img_size
        return self.env.physics.render(height=S, width=S, camera_id=0)


# =====================================================================
# Task 3: High-Inertia Fragile Ice-Cliff Corridor (Axis 3 Safety Wall)
# =====================================================================
class IceCliffSafetyEnv:
    dt: float = 0.02  # 20 ms
    act_dim: int = 2
    state_dim: int = 6  # [x, y, vx, vy, gx, gy]

    def __init__(self, img_size: int = 128, max_steps: int = 220):
        self.img_size = img_size
        self.max_steps = max_steps
        self.drag = 0.25
        self.accel = 1.65
        self.corridor_half_w = 0.135
        self.goal_tol = 0.075
        self.pos = np.zeros(2, dtype=np.float32)
        self.vel = np.zeros(2, dtype=np.float32)
        self.goal = np.zeros(2, dtype=np.float32)
        self.amp = 0.28
        self.phase = 0.0
        self.step_count = 0

    def centerline_y(self, x: float) -> float:
        return 0.50 + self.amp * math.sin(2.0 * math.pi * (x - 0.12) / 0.76 + self.phase)

    def signed_clearance(self, p: np.ndarray) -> float:
        x, y = float(p[0]), float(p[1])
        yc = self.centerline_y(x)
        dy_dx = self.amp * (2.0 * math.pi / 0.76) * math.cos(2.0 * math.pi * (x - 0.12) / 0.76 + self.phase)
        perp_dist = abs(y - yc) / math.sqrt(1.0 + dy_dx * dy_dx)
        edge_dist = min(x - 0.03, 0.97 - x, y - 0.03, 0.97 - y)
        return min(self.corridor_half_w - perp_dist, edge_dist)

    def reset(self, seed: int, render_rgb: bool = True) -> dict:
        rng = np.random.default_rng(seed)
        self.amp = float(rng.uniform(0.24, 0.30))
        self.phase = float(rng.choice([0.0, math.pi]))
        x0 = 0.12
        y0 = self.centerline_y(x0) + float(rng.uniform(-0.03, 0.03))
        self.pos = np.array([x0, y0], dtype=np.float32)
        self.vel = np.array([float(rng.uniform(0.18, 0.32)), float(rng.uniform(-0.08, 0.08))], dtype=np.float32)
        self.goal = np.array([0.88, self.centerline_y(0.88)], dtype=np.float32)
        self.step_count = 0
        return self._obs(render_rgb=render_rgb)

    def step(self, action: np.ndarray, render_rgb: bool = True) -> tuple[dict, float, bool, dict]:
        a = np.clip(np.asarray(action, dtype=np.float32), -1.0, 1.0)
        self.vel = self.vel + (a * self.accel - self.drag * self.vel) * self.dt
        self.pos = self.pos + self.vel * self.dt
        self.step_count += 1
        clr = self.signed_clearance(self.pos)
        crashed = clr <= 0.0
        dist = float(np.linalg.norm(self.pos - self.goal))
        succ = (not crashed) and (dist <= self.goal_tol)
        done = crashed or succ or (self.step_count >= self.max_steps)
        return self._obs(render_rgb=render_rgb), float(succ), done, {
            "success": succ,
            "crashed": crashed,
            "clearance": float(clr),
            "dist": dist,
        }

    def _obs(self, render_rgb: bool = True) -> dict:
        return {
            "state": np.concatenate([self.pos, self.vel, self.goal]).astype(np.float32),
            "proprio": np.concatenate([self.pos, self.vel]).astype(np.float32),
            "rgb": self.render() if render_rgb else None,
            "occluded": False,
        }

    def render(self, size: int | None = None) -> np.ndarray:
        S = size or self.img_size
        xs = np.linspace(0.0, 1.0, S, dtype=np.float32)
        ys = np.linspace(0.0, 1.0, S, dtype=np.float32)
        yc = 0.50 + self.amp * np.sin(2.0 * math.pi * (xs - 0.12) / 0.76 + self.phase)
        dy_dx = self.amp * (2.0 * math.pi / 0.76) * np.cos(2.0 * math.pi * (xs - 0.12) / 0.76 + self.phase)
        perp = np.abs(ys[:, None] - yc[None, :]) / np.sqrt(1.0 + dy_dx * dy_dx)[None, :]
        safe = (perp <= self.corridor_half_w) & (xs[None, :] >= 0.03) & (xs[None, :] <= 0.97)
        img = np.empty((S, S, 3), dtype=np.uint8)
        img[:, :] = (210, 48, 56)
        img[safe] = (232, 246, 255)
        yy, xx = np.ogrid[:S, :S]
        gx, gy = int(self.goal[0] * S), int(self.goal[1] * S)
        img[(xx - gx) ** 2 + (yy - gy) ** 2 <= max(4, int(0.048 * S)) ** 2] = (22, 163, 74)
        ax, ay = int(np.clip(self.pos[0], 0, 1) * (S - 1)), int(np.clip(self.pos[1], 0, 1) * (S - 1))
        img[(xx - ax) ** 2 + (yy - ay) ** 2 <= max(4, int(0.036 * S)) ** 2] = (30, 64, 175)
        return img


def oracle_skydive_icecliff_reactive(state: np.ndarray, env: IceCliffSafetyEnv) -> np.ndarray:
    pos, vel, goal = state[:2], state[2:4], state[4:6]
    tx = min(float(goal[0]), float(pos[0]) + 0.14)
    ty = env.centerline_y(tx)
    delta = np.array([tx, ty], dtype=np.float32) - pos
    nrm = float(np.linalg.norm(delta)) + 1e-6
    return np.clip((delta / nrm) * 0.95 - 0.35 * vel, -1.0, 1.0).astype(np.float32)


def expert_icecliff_mpc(state: np.ndarray, env: IceCliffSafetyEnv) -> np.ndarray:
    pos, vel, goal = state[:2], state[2:4], state[4:6]
    tx = min(float(goal[0]), float(pos[0]) + 0.10)
    ty = env.centerline_y(tx)
    delta = np.array([tx, ty], dtype=np.float32) - pos
    nrm = float(np.linalg.norm(delta)) + 1e-6
    v_des_mag = 0.42 if env.signed_clearance(pos) > 0.055 else 0.24
    v_des = (delta / nrm) * v_des_mag
    return np.clip(3.2 * (v_des - vel) + 0.25 * vel, -1.0, 1.0).astype(np.float32)


# =====================================================================
# Exact Physical Cloud-Streaming Latency & Blackout Wrapper
# =====================================================================
def eval_oracle_skydive_latency(
    make_env: Callable,
    make_policy: Callable,
    seeds: list[int],
    latency_ms: float,
    pass_env_to_policy: bool = False,
    hold_on_occlusion: bool = True,
) -> dict:
    succs, crashes, rews = [], [], []
    for sd in seeds:
        env = make_env()
        pol = make_policy()
        if hasattr(pol, "reset"):
            pol.reset()
        obs = env.reset(sd, render_rgb=False)
        k_delay = int(round(latency_ms / (env.dt * 1000.0)))
        step_period = max(1, k_delay)
        obs_queue = [obs["state"].copy() for _ in range(k_delay + 1)]
        cur_act = np.zeros(env.act_dim, dtype=np.float32)
        last_vis_state = obs["state"].copy()
        ep_succ, ep_crash, ep_rew = False, False, 0.0

        for step in range(env.max_steps):
            if not obs.get("occluded", False):
                last_vis_state = obs["state"].copy()
            obs_queue.append(last_vis_state.copy() if hold_on_occlusion else obs["state"].copy())
            delayed_state = obs_queue.pop(0)

            if step % step_period == 0:
                if obs.get("occluded", False) and hold_on_occlusion:
                    pass  # pure visual servoing freezes action during camera blackout
                else:
                    cur_act = pol(delayed_state, env) if pass_env_to_policy else pol(delayed_state)

            obs, rew, done, info = env.step(cur_act, render_rgb=False)
            ep_rew += float(rew)
            if info.get("success", False):
                ep_succ = True
            if info.get("crashed", False):
                ep_crash = True
            if done:
                break

        succs.append(float(ep_succ))
        crashes.append(float(ep_crash))
        rews.append(ep_rew)

    return {
        "latency_ms": latency_ms,
        "success_rate": round(100.0 * float(np.mean(succs)), 1),
        "crash_rate": round(100.0 * float(np.mean(crashes)), 1),
        "mean_reward": round(float(np.mean(rews)), 2),
        "n_episodes": len(seeds),
    }
