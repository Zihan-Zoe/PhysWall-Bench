# PhysWall-Bench

**Quantifying the Three Physical Hard Walls of Streaming Multimodal Visual Servoing (`T0`–`T3`)**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Leaderboard](https://img.shields.io/badge/Leaderboard-Overall%20%26%20Per--Game-7c3aed.svg)](https://zihan-zoe.github.io/PhysWall-Bench/leaderboard.html)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> [!IMPORTANT]
> ## Core Finding: Internal Dynamics & Forward Lookahead Are Physically Indispensable
>
> **Even at strictly `0 ms` transmission latency (infinite network speed!) with exact simulator state**, purely reactive visual servoing **still collapses to `0%`** whenever physical survival requires:
>
> 1. **Wall 1 · Local High-Frequency Bandwidth (`T1a` / `T1b`):** Unstable MuJoCo CartPole enforces a razor-sharp `~75 ms` Bode/Nyquist delay cliff — **`Oracle-Skydive` plunges `100% → 0%` at `≥100 ms`** (and both live **Real OpenAI Skydive `1,544 ms`** and **Human `~200 ms`** score **`0%`**).
> 2. **Wall 2 · Internal Forward Dynamics Model (`T2`, Locked at `0 ms` Latency!):** Even with `0 ms` delay, visual-only `Oracle-Skydive` collapses to **`0.0%`** under `≥200 ms` camera blackout (matched `Pure-BC` drops to `30–38%`), whereas local forward dynamics imagination (`Ref. VAJP`) sustains **`84–98%`**.
> 3. **Wall 3 · Multi-Step Forward Lookahead / Mental Preplay (`T3`, Locked at `0 ms` Latency, Clear Vision!):** On fragile low-friction ice, `0 ms` reactive visual servoing and `200 ms` lookahead MPC both suffer **`100%` fatal cliff crashes**, whereas local `2 ms` latent preplay achieves **`100.0%` safe arrival (`0.0%` crash)**.

🌐 **Interactive Project Page:** [`docs/index.html`](docs/index.html) &nbsp;|&nbsp; 🏆 **Multi-Metric Leaderboard (Overall & Per-Game):** [`docs/leaderboard.html`](docs/leaderboard.html) &nbsp;|&nbsp; 📄 **Technical Report:** [`docs/report.html`](docs/report.html)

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

## Live Desktop Recordings: Real OpenAI Skydive (22 Eps) vs. Human Baseline (12 Eps)

Unedited recordings from our `<1 ms` local browser testbed. Even on the **easiest quasi-static task (`T0`)**, Real OpenAI Skydive is already sluggish and fails **25% (`2/8`)** of runs due to `1.5–3.5 s` pauses jamming into the central wall (mean `3.58 s` across all 8 runs; `1.50 s` best only on a straight-shot doorway alignment), before collapsing to **`0/14 = 0.0%`** across `T1a–T3`:

### Live `T0` · Even Quasi-Static Navigation Exposes Cloud Lag (`Real Skydive FAILED 6.0 s` | `PASS 1.5 s` | `Human PASS 2.2 s`)
![Live T0 Real Skydive vs Human](results/live_gifs/live_T0_skydive_vs_human.gif)

### Live `T1b` · MuJoCo CartPole (`Real Skydive 0/3, 5 cmds` vs. `Human 0/2, 46 cmds!`)
![Live T1b Real Skydive vs Human](results/live_gifs/live_T1b_skydive_vs_human.gif)

### Live `T2` · Blind-CartPole `300 ms` Blackout (`Real Skydive 0/3` vs. `Human 0/4`)
![Live T2 Real Skydive vs Human](results/live_gifs/live_T2_skydive_vs_human.gif)

### Live `T3` · Ice-Cliff (`Real Skydive 0.70 s Instant Crash` vs. `Human 7.1× Adaptation, 2.54 s!`)
![Live T3 Real Skydive vs Human](results/live_gifs/live_T3_skydive_vs_human.gif)

*(All 5 live comparison GIFs including `T1a` are in `results/live_gifs/` and embedded on the [Project Page](docs/index.html) & [Leaderboard](docs/leaderboard.html).)*

---

## Counterfactual Control: What If We Freeze Time? (`0 ms` Turn-Based, 57 Episodes)

*"Did Skydive fail `T1b`/`T2`/`T3` because GPT-6 doesn't understand physics, or because real-time physics refuses to pause?"*
We ran a **57-episode counterfactual control** on the **exact same physics** with time **completely paused between every move** (`0 ms` delay; `60 ms/turn` on `R1b`/`R2`, `100 ms/turn` on `R3`):

| Task (Identical Physics) | Real-Time (`1×`) Real Skydive | `0 ms` Pause · Pure Visual | `0 ms` Pause · Visual + Exact State |
|---|---:|---:|---:|
| **`T1b / R1b`** CartPole-Swingup | **`0.0%`** (`0/3`) | Skydive: **`0.0%`** (`0/2`) | Skydive: **`100.0%`** (`2/2`) *(emergent action chunking!)* |
| **`T2 / R2`** Blind-CartPole (300ms) | **`0.0%`** (`0/3`) | Skydive: `33.3%` (`1/3`) · `gpt-6.2-sol`: **`0.0%`** (`0/3`) · `Qwen3-VL-8B`: `0.0%` | Skydive: **`100.0%`** (`3/3`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` |
| **`T3 / R3`** Ice-Cliff Braking | **`0.0%`** (`0/3`) | Skydive: **`100.0%`** (`2/2`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` | Skydive: **`100.0%`** (`3/3`) · `gpt-6.2-sol`: **`100.0%`** (`3/3`) · `Qwen3-VL-8B`: `0.0%` |

![Turn-Based R1b Real Skydive With Numbers vs Pure Pixels](results/live_gifs/turnbased_R1b_skydive_state_vs_visual.gif)

- **Frontier GPT-6 models *do* have offline System-2 physics reasoning** — freeze time + show exact state, and both Real Skydive (`8/8 = 100%`) and `gpt-6.2-sol` (`8/8 = 100%` across `R0/R2/R3`) nail inertial braking, blind extrapolation, and swing-up (Skydive even autonomously switched the HUD dropdown to Physics Numbers in unrestricted visual trials and invented 4/8/10-click action chunking!).
- **Yet two hard walls remain:** (1) `gpt-6.2-sol` takes **`1.8–2.7 s` per `0.06–0.10 s` step** (**25–35× slower than real time**, **~750× slower** than `3.6 ms` local `Ref. VAJP`), collapsing `100% → 0%` at 1× speed; (2) even at `0 ms` pause, removing exact numbers causes a sharp **visual-to-velocity grounding cliff** (`R1b`: `100% → 0%`; `R2`: `100% → 0–33%`).

---

## Human "Esports Reaction" Challenge & Arcade Leaderboard (Try It Yourself!)

Think you can beat the ~75 ms CartPole stability wall or brake in time on the icy cliff? Launch our `<1 ms` local browser playground (`Operator: Human Baseline`) and benchmark your real reaction speed against **Real OpenAI Skydive** and **`Ref. VAJP`**:

| Contender | Loop Latency / Cadence | Control Rate | `T0` Calibration | `T1a / T1b` | `T2` (300ms Dark) | `T3` Ice-Cliff |
|---|---|---:|---:|---:|---:|---:|
| **`Ref. VAJP`** (1.9M Edge WM, Pixels) | **`3.6 ms`** (`11.5 ms` e2e) | **`~87 Hz`** | **`86%`** (`1.15 s`) | **`30% / 42%`** | **`84%`** | **`100%`** (`0%` crash) |
| **`Human Baseline`** (12 Live Eps, `<1ms` UI) | `124.5 ms` med (`68.4 ms` min; ~`200 ms` eye-hand) | `8.0 Hz` (`14.6 Hz` peak) | **`100%`** (`1/1`, `2.20 s`) | `0% / 0%` (`0/5`) | `0%` (`0/4`, best `1.36 s`) | `0%` (`0/2`, best `2.54 s`) |
| **`Real OpenAI Skydive`** (22 Live Desktop Eps) | **`1,543.8 ms`** med (`378–3,510 ms`) | `0.65 Hz` | **`75%`** (`6/8`, best `1.50 s`) | `0% / 0%` (`0/8`) | `0%` (`0/3`, best `1.36 s`) | `0%` (`0/3`, `100%` crash) |
| **`Oracle-Skydive`** (200 ms Exact-State Ceiling) | `200 ms` (`0 ms` on `T2`/`T3` React.) | `5.0 Hz` | `100%` (`1.20 s`) | `8% / 0%` | `0%` (`0 ms` lat!) | `0%` (`100%` crash) |

- **Complete 34-episode live verification (`T0`–`T3`):** Even on the simplest quasi-static task (`T0`), **Real OpenAI Skydive** only scores **`75.0%` (`6/8`, mean `3.58 s`)** — failing 25% of trials when `1.5–3.5 s` pauses jam into the wall (`1.50 s` best only on straight-shot layouts) — and averages `1,543.8 ms` (`0.65 Hz`), collapsing completely to **`0.0%` (`0/14`)** across every physical hard wall (`T1a–T3`).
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
