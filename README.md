# PhysWall-Bench

**Real-Time Physical Hard Walls vs. Time-Frozen Reasoning in Streaming Multimodal Agents**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Leaderboard](https://img.shields.io/badge/Leaderboard-Overall%20%26%20Per--Game-7c3aed.svg)](https://zihan-zoe.github.io/PhysWall-Bench/leaderboard.html)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> [!IMPORTANT]
> ## Core Conclusion
> **Frontier LLMs already possess slow System-2 physics — yet still fail real-time physics without a fast local world model.**
>
> 1. **Offline System-2 Physics Works:** Pause time and provide exact state → frontier GPT-6 models solve swing-up, blackout balance, and icy braking (even inventing multi-step action chunking).
> 2. **Pure Pixels Break Velocity Grounding:** Remove exact numbers while keeping time paused → accuracy plunges on dynamic visual tasks.
> 3. **Real-Time Physics Never Presses Pause:** At `1×` speed, slow cloud reasoning and reactive visual servoing both collapse — making **fast edge-local internal dynamics & forward lookahead** physically indispensable.

🌐 **Project Page:** [`docs/index.html`](docs/index.html) &nbsp;|&nbsp; 🏆 **Full Interactive Rank Leaderboard (Overall & 5 Games):** [`docs/leaderboard.html`](docs/leaderboard.html) &nbsp;|&nbsp; 📄 **Report:** [`docs/report.html`](docs/report.html)

---

## 🏆 Overall Real-Time Rank Leaderboard

Ranked by our **Multi-Metric PhysWall Index** (combining Physical Wall SR, Control Rate, Survival Endurance, and Clear Speed — open [`docs/leaderboard.html`](docs/leaderboard.html) for interactive sorting, all 5 individual game leaderboards, and live JSON self-testing!):

| Rank | Contender | PhysWall Index | Wall SR (`T1a–T3`) | Control Rate | `T0` Best Clear | `T3` Best Survival |
|---:|---|---:|---:|---:|---:|---:|
| **#1** | **`Oracle Ideal (0 ms + MPC)`** *(Exact-State Ceiling)* | **84.8** | 75.0% | 100.0 Hz | 0.90 s | 3.34 s |
| **#2** | **`Ref. VAJP (1.9M Edge WM)`** *(Pixels Only)* | **80.7** | **64.0%** | **87.0 Hz** | 1.15 s | **3.06 s** (`0%` crash) |
| **#3** | **`Zoe`** *(Human · Zero-Shot, `<1 ms` UI)* | **38.9** | 0.0% | **8.0 Hz** (`14.6 Hz` peak) | 2.20 s | **2.54 s** (`7.1×` adapt) |
| **#4** | **`Oracle-Skydive (200 ms)`** *(Exact-State Cloud Bound)* | **38.1** | 2.0% | 5.0 Hz | 0.90 s | 0.92 s |
| **#5** | **`Real OpenAI Skydive`** *(Live Desktop · 22 Eps)* | **25.2** | 0.0% | 0.65 Hz | 1.50 s | 0.70 s |

---

## 1. Freeze Time (`0 ms` Pause): Counterfactual Control (57 Episodes)

Same physics, **paused between every move**.

### `R1b` CartPole-Swingup · Real Skydive: With Numbers (`100%`, Action Chunking) vs. Pure Pixels (`0%`)
![Turn-Based R1b Real Skydive With Numbers vs Pure Pixels](results/live_gifs/turnbased_R1b_skydive_state_vs_visual.gif)

### `R2` Blackout & `R3` Ice-Cliff · Skydive `R2` (+State `100%`) | `gpt-6.2-sol R2` (Pixels `0%`) | Skydive `R3` (Pixels `100%`)
![Turn-Based R2 and R3 Counterfactual](results/live_gifs/turnbased_R2_R3_counterfactual.gif)

| Task | `1×` Real-Time (Skydive) | `0 ms` Pause · Pure Visual | `0 ms` Pause · Visual + State |
|---|---:|---:|---:|
| **`T1b / R1b`** CartPole-Swingup | `0.0%` (`0/3`) | Skydive: **`0.0%`** (`0/2`) | Skydive: **`100.0%`** (`2/2`) |
| **`T2 / R2`** Blind-CartPole (`300 ms`) | `0.0%` (`0/3`) | Skydive: `33%` · `gpt-6.2-sol`: **`0%`** · `Qwen-8B`: `0%` | Skydive / `gpt-6.2-sol`: **`100%`** · `Qwen-8B`: `0%` |
| **`T3 / R3`** Ice-Cliff Braking | `0.0%` (`0/3`) | Skydive / `gpt-6.2-sol`: **`100%`** · `Qwen-8B`: `0%` | Skydive / `gpt-6.2-sol`: **`100%`** · `Qwen-8B`: `0%` |

- **Notable live behaviors:** In unrestricted visual-only trials, Real Skydive **autonomously clicked the HUD dropdown to enable Physics Numbers**, and on `R1b` spontaneously invented **4/8/10-click action chunking**.

---

## 2. Press PLAY (`1×` Real Time): Real OpenAI Skydive vs. Human Baseline

### `T3` Ice-Cliff · Real Skydive (`0.70 s` Crash) vs. Human (`2.54 s`, `7.1×` Adaptation)
![Live T3 Real Skydive vs Human](results/live_gifs/live_T3_skydive_vs_human.gif)

### `T2` Blind-CartPole (`300 ms` Blackout) · Real Skydive (`0/3`) vs. Human (`0/4`)
![Live T2 Real Skydive vs Human](results/live_gifs/live_T2_skydive_vs_human.gif)

### `T1b` CartPole-Swingup · Real Skydive (`0/3`, 5 cmds) vs. Human (`0/2`, 46 cmds)
![Live T1b Real Skydive vs Human](results/live_gifs/live_T1b_skydive_vs_human.gif)

### `T0` Quasi-Static TwoRoom · Real Skydive (`FAILED 6.0 s` | `PASS 1.5 s`) vs. Human (`PASS 2.2 s`)
![Live T0 Real Skydive vs Human](results/live_gifs/live_T0_skydive_vs_human.gif)

---

## 3. Exact-State Oracles vs. Compact `1.9M` Edge World Model (50 Seeds)

Left = **`Oracle-Skydive`** (exact simulator state) · Right = **`Ref. VAJP`** (`1.9M` edge pixel world model, [*arXiv:2612.29977*](https://arxiv.org/pdf/2612.29977)).

### `T3` Ice-Cliff (`0 ms` Reactive `0%` / `100%` Crash vs. `Ref. VAJP + 2 ms Preplay` `100%` / `0%` Crash)
![T3 Ice-Cliff Safety](results/gifs/T3_icecliff_skydive_vs_vajp.gif)

### `T2` Blind-CartPole (`0 ms` Latency · Oracle `0%` | `Pure-BC` `36%` | `Ref. VAJP` `84%`)
![T2 Blind CartPole](results/gifs/T2_blind_cartpole_300ms_vs_vajp.gif)

### `T1b` CartPole-Swingup (`Oracle ≥100 ms = 0%` vs. `Ref. VAJP = 42%`)
![T1b CartPole Swingup](results/gifs/T1b_cartpole_skydive100ms_vs_vajp.gif)

### `T1a` Pendulum-Swingup (`Oracle 200 ms = 8%` vs. `Ref. VAJP = 30%`)
![T1a Pendulum Swingup](results/gifs/T1a_pendulum_skydive200ms_vs_vajp.gif)

### `T0` TwoRoom Calibration (`Oracle 200 ms = 100%` | `Ref. VAJP = 86%`)
![T0 TwoRoom Calibration](results/gifs/T0_tworoom_calibration.gif)

---

## 4. Quickstart (Pure CPU — macOS / Windows / Linux)

```bash
pip install -r requirements.txt
# Windows Python 3.9: py -m pip install --only-binary=mujoco mujoco==3.2.3 dm_control==1.0.23 numpy pillow

python -m physwall_bench.eval_oracle_skydive --episodes 50   # Reproduce Oracle curves (<60s)
python -m physwall_bench.web_playground                      # Live browser playground (localhost:8090)
```

## Reference
- **Ref. VAJP:** Zihan Jin, Dongze Ye, Shawn Li, Yuehan Qin, Defu Cao, and Yue Zhao, [*Masked Video-Action Prediction*](https://arxiv.org/pdf/2612.29977), `arXiv:2612.29977`, 2026.
