# PhysWall-Bench

**Quantifying the Three Physical Hard Walls of Streaming Multimodal Visual Servoing (`T0`–`T3`)**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Leaderboard](https://img.shields.io/badge/Leaderboard-Overall%20%26%20Per--Game-7c3aed.svg)](https://zihan-zoe.github.io/PhysWall-Bench/leaderboard.html)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Core Finding:** Even at strictly **`0 ms` transmission latency**, purely reactive visual servoing collapses to **`0%`** without an **internal forward dynamics model (`T2`)** and **quantitative multi-step forward lookahead (`T3`)**, on top of local high-frequency bandwidth (`T1`).  
> 🌐 **Full Interactive Project Page:** [`docs/index.html`](docs/index.html) · 🏆 **Interactive Multi-Metric Leaderboard (Overall & Per-Game):** [`docs/leaderboard.html`](docs/leaderboard.html) · 📄 **Technical Report:** [`docs/report.html`](docs/report.html)

---

## Visual Task Gallery (Identical Held-Out Seeds `1000..1049`)

Left = **`Oracle-Skydive`** (exact simulator state + analytical optimal controller under streaming constraints) · Right = **`Ref. VAJP`** (`1.90M` local pixel-to-action world model, [*Masked Video-Action Prediction*](https://arxiv.org/pdf/2612.29977)).

### `T0` · Axis 0 Calibration: Quasi-Static TwoRoom (`Oracle 200 ms = 100.0%` | `Ref. VAJP = 86.0%`)
![T0 TwoRoom Calibration](results/gifs/T0_tworoom_calibration.gif)

### `T1a` · Axis 1a Latency Wall: Real MuJoCo Pendulum-Swingup (`Oracle 200 ms = 8.0%` | `Ref. VAJP = 30.0%`)
![T1a Pendulum Swingup](results/gifs/T1a_pendulum_skydive200ms_vs_vajp.gif)

### `T1b` · Axis 1b Latency Wall: Real MuJoCo CartPole-Swingup (`Oracle >=100 ms = 0.0%` | `Ref. VAJP = 42.0%`)
![T1b CartPole Swingup](results/gifs/T1b_cartpole_skydive100ms_vs_vajp.gif)

### `T2` · Axis 2 Occlusion Wall (0 ms Latency!): MuJoCo Blind-CartPole (`Oracle 0 ms, 300 ms Dark = 0.0%` | `Pure-BC = 36%` | `Ref. VAJP = 84%`)
![T2 Blind CartPole](results/gifs/T2_blind_cartpole_300ms_vs_vajp.gif)

### `T3` · Axis 3 Safety Preplay Wall (0 ms Latency!): Fragile Ice-Cliff (`Oracle Reactive 0 ms = 0% / 100% Crash` | `Ref. VAJP + 2 ms Preplay = 100% / 0% Crash`)
![T3 Ice-Cliff Safety](results/gifs/T3_icecliff_skydive_vs_vajp.gif)

---

## Human "Esports Reaction" Challenge & Arcade Leaderboard (Try It Yourself!)

Think you can beat the ~75 ms CartPole stability wall or brake in time on the icy cliff? Launch our `<1 ms` local browser playground (`Operator: Human Baseline`) and benchmark your real reaction speed against **Real OpenAI Skydive** and **`Ref. VAJP`**:

| Contender | Loop Latency / Cadence | Control Rate | `T0` Calibration | `T1a / T1b` | `T2` (300ms Dark) | `T3` Ice-Cliff |
|---|---|---:|---:|---:|---:|---:|
| **`Ref. VAJP`** (1.9M Edge WM, Pixels) | **`3.6 ms`** (`11.5 ms` e2e) | **`~87 Hz`** | **`86%`** (`1.15 s`) | **`30% / 42%`** | **`84%`** | **`100%`** (`0%` crash) |
| **`Human Baseline`** (12 Live Eps, `<1ms` UI) | `124.5 ms` med (`68.4 ms` min; ~`200 ms` eye-hand) | `8.0 Hz` (`14.6 Hz` peak) | **`100%`** (`1/1`, `2.20 s`) | `0% / 0%` (`0/5`) | `0%` (`0/4`, best `1.36 s`) | `0%` (`0/2`, best `2.54 s`) |
| **`Real OpenAI Skydive`** (22 Live Desktop Eps) | **`1,543.8 ms`** med (`378–3,510 ms`) | `0.65 Hz` | **`75%`** (`6/8`, best `1.50 s`) | `0% / 0%` (`0/8`) | `0%` (`0/3`, best `1.36 s`) | `0%` (`0/3`, `100%` crash) |
| **`Oracle-Skydive`** (200 ms Exact-State Ceiling) | `200 ms` (`0 ms` on `T2`/`T3` React.) | `5.0 Hz` | `100%` (`1.20 s`) | `8% / 0%` | `0%` (`0 ms` lat!) | `0%` (`100%` crash) |

- **Complete 34-episode live verification (`T0`–`T3`):** **Real OpenAI Skydive** solves quasi-static `T0` at **`75.0%` (`6/8`, best `1.50 s` in 2 clicks — faster than human `2.20 s`!)**, proving zero browser-UI barrier, yet averages `1,543.8 ms` (`0.65 Hz`) and collapses to **`0.0%` (`0/14`)** across every physical hard wall (`T1a–T3`).
- **Carbon hits the exact same physical wall:** Even with rapid **`68.4 ms` (~14.6 Hz)** keypress bursts — easily clearing `T0` in `2.20 s` — a zero-shot human's biological visual-motor latency (**`~180–250 ms`**) scores **`0.0%` (`0/11`)** across `T1a–T3`, while on `T3` Ice-Cliff human survival jumped **7× in one trial** (`0.36 s → 2.54 s`) once the brain began pre-braking!
- **Challenge the leaderboard:** Play `T0`–`T3` locally (`Operator: Human Baseline`), click **Export JSON Log**, and submit your best verified JSON + auto-recorded GIFs via GitHub Issue / PR!

---

## Quickstart (macOS / Windows / Linux — Pure CPU, No GPU Needed)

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
