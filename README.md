# PhysWall-Bench

**Quantifying the Three Physical Hard Walls of Streaming Multimodal Visual Servoing (`T0`–`T3`)**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Core Finding:** Even at strictly **`0 ms` transmission latency**, purely reactive visual servoing collapses to **`0%`** without an **internal forward dynamics model (`T2`)** and **quantitative multi-step forward lookahead (`T3`)**, on top of local high-frequency bandwidth (`T1`).  
> 🌐 **Full Interactive Project Page (Controlled Variables, Master Scoreboard, Fairness Analysis & Curves):** [`docs/index.html`](docs/index.html)  
> 📄 **Technical Report Page:** [`docs/report.html`](docs/report.html)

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
