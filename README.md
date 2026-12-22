# PhysWall-Bench

**Real-Time Physical Hard Walls vs. Time-Frozen Physical Reasoning in Streaming Multimodal Agents (`T0`–`T3` / `R0`–`R3`)**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Leaderboard](https://img.shields.io/badge/Leaderboard-Overall%20%26%20Per--Game-7c3aed.svg)](https://zihan-zoe.github.io/PhysWall-Bench/leaderboard.html)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> [!IMPORTANT]
> ## Core Conclusion: Frontier LLMs Already Have Slow System-2 Physics — Yet Still Fail Real-Time Physics Without a Fast Local World Model
>
> Across **50-seed mathematical Oracles**, **34 real-time live episodes** (Real OpenAI Skydive + Human), and a **57-episode 0-delay time-frozen counterfactual** (Real Skydive, `gpt-6.2-sol`, `Qwen3-VL-8B`), PhysWall-Bench isolates **three distinct physical walls**:
>
> 1. **Emergent Offline System-2 Physics (`100%` When Time Freezes + Exact State):** Pause physics between moves (`0 ms` delay) and supply exact state telemetry → both **Real OpenAI Skydive (`8/8 = 100%`)** and **`gpt-6.2-sol` (`8/8 = 100%`)** solve nonlinear CartPole swing-up (`R1b`), 300 ms blackout balance (`R2`), and icy cliff braking (`R3`) — even spontaneously inventing **4/8/10-click action chunking** and **autonomously clicking the HUD dropdown to enable physics numbers**! *(By contrast, 8B `Qwen3-VL-8B` still scores `0%` even with exact state & equations.)*
> 2. **The Visual-to-Velocity Grounding Cliff (Even at `0 ms` Pause!):** Remove exact numbers while keeping time frozen (`0 ms` delay) → **Skydive drops `100% → 0%` (`R1b`) and `100% → 33%` (`R2`)**, and **`gpt-6.2-sol` drops `100% → 0%` (`R2`)** because reading precise angular velocity from pixels remains unreliable.
> 3. **The Unbreakable Real-Time Wall (`100%` Paused → `0%` at `1×` Speed — `25×`–`750×` Speed Chasm):** `gpt-6.2-sol` requires **`1.8–2.7 s` of thinking per `0.06–0.10 s` physics step** (`25–35×` slower than real time; **~750× slower** than a `3.6 ms` local world model). Once physics runs at `1×` speed, **Real Skydive (`0/14`)**, **humans (`0/11`)**, and even **exact-state Oracles** (`≥100 ms` delay on `T1b`, `0 ms` visual-only blackout on `T2`, `0 ms` reactive / `200 ms` MPC on `T3`) all collapse to **`0%`** — proving that **fast edge-local internal dynamics & forward lookahead (`Ref. VAJP`: `84–98%` blind survival, `100%` safe Ice-Cliff) are physically indispensable**.

🌐 **Interactive Project Page:** [`docs/index.html`](docs/index.html) &nbsp;|&nbsp; 🏆 **Multi-Metric Leaderboard (Overall & Per-Game):** [`docs/leaderboard.html`](docs/leaderboard.html) &nbsp;|&nbsp; 📄 **Technical Report:** [`docs/report.html`](docs/report.html)

---

## 1. Counterfactual Proof: Freeze Time (`0 ms` Pause) — What Frontier Models *Can* and *Cannot* Do (57 Episodes)

*"Did Real OpenAI Skydive fail `T1b`/`T2`/`T3` because GPT-6 doesn't understand physics, or because real-time physics refuses to pause?"*
We tested the **exact same physics** with time **paused between every move** (`60 ms/turn` on `R1b`/`R2`, `100 ms/turn` on `R3`):

### `R1b` (`0 ms` Pause) · Real Skydive: `100%` With Numbers (Emergent Action Chunking!) vs. `0%` Pure Pixels
![Turn-Based R1b Real Skydive With Numbers vs Pure Pixels](results/live_gifs/turnbased_R1b_skydive_state_vs_visual.gif)

### `R2` & `R3` (`0 ms` Pause) · Skydive `R2` (+State `100%`) | `gpt-6.2-sol R2` (Pixels `0%`) | Skydive `R3` (Pixels w/ Vel. Arrow `100%`)
![Turn-Based R2 and R3 Counterfactual](results/live_gifs/turnbased_R2_R3_counterfactual.gif)

| Task (Identical Physics) | Real-Time (`1×`) Real Skydive | `0 ms` Pause · Pure Visual | `0 ms` Pause · Visual + Exact State |
|---|---:|---:|---:|
| **`T1b / R1b`** CartPole-Swingup | **`0.0%`** (`0/3`) | Skydive: **`0.0%`** (`0/2`) | Skydive: **`100.0%`** (`2/2`) *(4/8/10-click action chunking!)* |
| **`T2 / R2`** Blind-CartPole (300ms) | **`0.0%`** (`0/3`) | Skydive: `33.3%` (`1/3`) · `gpt-6.2-sol`: **`0.0%`** (`0/3`) · `Qwen3-VL-8B`: `0.0%` | Skydive: **`100.0%`** (`3/3`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` |
| **`T3 / R3`** Ice-Cliff Braking | **`0.0%`** (`0/3`) | Skydive: **`100.0%`** (`2/2`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` | Skydive: **`100.0%`** (`3/3`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` |

---

## 2. Press PLAY (`1×` Real Time): Live Desktop Recordings — Real OpenAI Skydive (22 Eps) vs. Human Baseline (12 Eps)

Once physics runs at `1×` real time on our `<1 ms` local browser testbed, **Real OpenAI Skydive** (`1,544 ms` median / `0.65 Hz`) collapses to **`0/14 = 0.0%`** across all physical hard walls (`T1a–T3`), and even fails **25% (`2/8`)** on quasi-static `T0` due to `1.5–3.5 s` pauses jamming into the divider wall — while biological human eye-hand latency (`~200 ms`, despite `68.4 ms` keypress bursts) hits the exact same `~75 ms` wall (`0/11` across `T1a–T3`):

### Live `T3` · Ice-Cliff (`Real Skydive 0.70 s Instant Crash` vs. `Human 7.1× Mental Braking Adaptation, 2.54 s!`)
![Live T3 Real Skydive vs Human](results/live_gifs/live_T3_skydive_vs_human.gif)

### Live `T2` · Blind-CartPole `300 ms` Blackout (`Real Skydive 0/3` vs. `Human 0/4`)
![Live T2 Real Skydive vs Human](results/live_gifs/live_T2_skydive_vs_human.gif)

### Live `T1b` · MuJoCo CartPole (`Real Skydive 0/3, 5 cmds` vs. `Human 0/2, 46 cmds!`)
![Live T1b Real Skydive vs Human](results/live_gifs/live_T1b_skydive_vs_human.gif)

### Live `T0` · Even Quasi-Static Navigation Exposes Cloud Lag (`Real Skydive FAILED 6.0 s` | `PASS 1.5 s` | `Human PASS 2.2 s`)
![Live T0 Real Skydive vs Human](results/live_gifs/live_T0_skydive_vs_human.gif)

---

## 3. Exact-State Theoretical Oracles vs. Compact `1.9M` Edge World Model (50 Held-Out Seeds `1000..1049`)

Left = **`Oracle-Skydive`** (0-parameter analytical physics controller reading exact simulator state `qpos, qvel`, `100%` at `0 ms` on every task) · Right = **`Ref. VAJP`** (`1.90M` local pixel-to-action world model, `3.6 ms` core / `11.5 ms` pixel e2e, [*Masked Video-Action Prediction*](https://arxiv.org/pdf/2612.29977)):

### `T3` · Axis 3 Safety Preplay Wall (`0 ms` Latency!): Fragile Ice-Cliff (`Oracle Reactive 0 ms = 0% / 100% Crash` | `Ref. VAJP + 2 ms Preplay = 100% / 0% Crash`)
![T3 Ice-Cliff Safety](results/gifs/T3_icecliff_skydive_vs_vajp.gif)

### `T2` · Axis 2 Occlusion Wall (`0 ms` Latency!): MuJoCo Blind-CartPole (`Oracle 0 ms, 300 ms Dark = 0.0%` | `Pure-BC = 36%` | `Ref. VAJP = 84%`)
![T2 Blind CartPole](results/gifs/T2_blind_cartpole_300ms_vs_vajp.gif)

### `T1b` · Axis 1b Latency Wall: Real MuJoCo CartPole-Swingup (`Oracle >=100 ms = 0.0%` | `Ref. VAJP = 42.0%`)
![T1b CartPole Swingup](results/gifs/T1b_cartpole_skydive100ms_vs_vajp.gif)

### `T1a` · Axis 1a Latency Wall: Real MuJoCo Pendulum-Swingup (`Oracle 200 ms = 8.0%` | `Ref. VAJP = 30.0%`)
![T1a Pendulum Swingup](results/gifs/T1a_pendulum_skydive200ms_vs_vajp.gif)

### `T0` · Axis 0 Fairness Calibration: Quasi-Static TwoRoom (`Oracle 200 ms = 100.0%` | `Ref. VAJP = 86.0%`)
![T0 TwoRoom Calibration](results/gifs/T0_tworoom_calibration.gif)

---

## 4. Real-Time Leaderboard & Human "Esports Reaction" Challenge (Try It Yourself!)

Think you can beat the `~75 ms` CartPole stability wall or brake in time on the icy cliff? Launch our `<1 ms` local browser playground (`Operator: Human Baseline`), export your JSON, and drop it onto [`docs/leaderboard.html`](docs/leaderboard.html) to rank yourself live!

| Contender | Loop Latency / Cadence | Control Rate | `T0` Calibration | `T1a / T1b` | `T2` (300ms Dark) | `T3` Ice-Cliff |
|---|---|---:|---:|---:|---:|---:|
| **`Ref. VAJP`** (1.9M Edge WM, Pixels) | **`3.6 ms`** (`11.5 ms` e2e) | **`~87 Hz`** | **`86%`** (`1.15 s`) | **`30% / 42%`** | **`84%`** | **`100%`** (`0%` crash) |
| **`Human Baseline`** (12 Live Eps, `<1ms` UI) | `124.5 ms` med (`68.4 ms` min; ~`200 ms` eye-hand) | `8.0 Hz` (`14.6 Hz` peak) | **`100%`** (`1/1`, `2.20 s`) | `0% / 0%` (`0/5`) | `0%` (`0/4`, best `1.36 s`) | `0%` (`0/2`, best `2.54 s`) |
| **`Real OpenAI Skydive`** (22 Live Desktop Eps) | **`1,543.8 ms`** med (`378–3,510 ms`) | `0.65 Hz` | **`75%`** (`6/8`, mean `3.58 s`) | `0% / 0%` (`0/8`) | `0%` (`0/3`, best `1.36 s`) | `0%` (`0/3`, `100%` crash) |
| **`Oracle-Skydive`** (200 ms Exact-State Ceiling) | `200 ms` (`0 ms` on `T2`/`T3` React.) | `5.0 Hz` | `100%` (`0.90 s`) | `8% / 0%` | `0%` (`0 ms` lat!) | `0%` (`100%` crash) |

---

## 5. Quickstart (macOS / Windows / Linux — Pure CPU, No GPU Needed)

```bash
# 1. Install lightweight dependencies (Python 3.10+)
pip install -r requirements.txt
# (If on Windows with Python 3.9, install prebuilt wheels directly:
#  py -m pip install --only-binary=mujoco mujoco==3.2.3 dm_control==1.0.23 numpy pillow)

# 2. Reproduce all Oracle-Skydive theoretical upper-bound curves (50 held-out seeds, <60s)
python -m physwall_bench.eval_oracle_skydive --episodes 50

# 3. Launch Live Browser Playground for Real OpenAI Skydive / Human Evaluation (http://localhost:8090)
python -m physwall_bench.web_playground
```

Every finished episode in the browser playground automatically saves an annotated `.gif` and full millisecond command/physics `.json` log to `live_recordings/`.

## Reference Local World Model

- **Ref. VAJP:** Zihan Jin, Dongze Ye, Shawn Li, Yuehan Qin, Defu Cao, and Yue Zhao, [*Masked Video-Action Prediction*](https://arxiv.org/pdf/2612.29977), `arXiv:2612.29977`, 2026.
