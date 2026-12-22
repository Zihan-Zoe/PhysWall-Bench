# PhysWall-Bench

**Quantifying the Three Physical Hard Walls of Streaming Multimodal Visual Servoing (`T0`–`T3`)**

[![Project Page](https://img.shields.io/badge/Project%20Page-Live%20Showcase-2563eb.svg)](https://zihan-zoe.github.io/PhysWall-Bench/)
[![Technical Report](https://img.shields.io/badge/Technical%20Report-HTML%20Page-0f766e.svg)](https://zihan-zoe.github.io/PhysWall-Bench/report.html)
[![Ref. VAJP Paper](https://img.shields.io/badge/Ref.%20VAJP-arXiv%3A2612.29977-b31b1b.svg)](https://arxiv.org/pdf/2612.29977)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> 🌐 **Full Project Page (Animated GIF Gallery, Controlled Variables, Scoreboard, Fairness Analysis & Diagnostic Curves):** [`docs/index.html`](docs/index.html) → goes live at `https://zihan-zoe.github.io/PhysWall-Bench/` once switched to Public with GitHub Pages (`main / docs`).  
> 📄 **Technical Report Page:** [`docs/report.html`](docs/report.html) → goes live at `https://zihan-zoe.github.io/PhysWall-Bench/report.html`.  
> *(While this repository is Private, download ZIP and double-click `docs/index.html` or `docs/report.html` to view the full light-theme pages locally in Chrome!)*

---

## Repository Contents

| Path | Description |
|---|---|
| `docs/index.html` | **Flagship Project Page** (light academic layout — Controlled Variables, Animated GIF Gallery, Master Table, Config & Fairness Box, Diagnostic Curves, links to Code & Report) |
| `docs/report.html` | **Technical Report Page** (full structured HTML paper with figures, tables & citations) |
| `physwall_bench/tasks.py` | Standalone environments (`T0`, `T1a`, `T1b`, `T2`, `T3`) + `Oracle-Skydive` Reactive & `Oracle-MPC` theoretical upper bounds |
| `physwall_bench/eval_oracle_skydive.py` | 1-command script reproducing all `Oracle-Skydive` latency / blackout / safety curves (<60s) |
| `physwall_bench/web_playground.py` | Pure-CPU cross-platform live browser playground (`http://localhost:8090`) for **Real OpenAI Skydive** / humans with automatic GIF + millisecond trajectory logging (`live_recordings/`) |
| `results/` | Verified JSON scorecards, annotated comparison GIFs, and diagnostic figures |

---

## Quickstart (macOS / Windows / Linux — Pure CPU, No GPU Required)

```bash
# 1. Install lightweight dependencies
pip install -r requirements.txt

# 2. Reproduce all Oracle-Skydive theoretical upper-bound curves (50 held-out seeds, <60s)
python -m physwall_bench.eval_oracle_skydive --episodes 50

# 3. Launch Live Browser Playground for Real OpenAI Skydive / Human Evaluation
python -m physwall_bench.web_playground
# (On Windows, if `python` opens Microsoft Store, use `py -m physwall_bench.web_playground`)
```

Open **`http://localhost:8090`** in Chrome. Every finished episode automatically saves an annotated `.gif` and full millisecond command/physics `.json` log to `live_recordings/`.

## Reference Local World Model

- **Ref. VAJP:** Zihan Jin, Dongze Ye, Shawn Li, Yuehan Qin, Defu Cao, and Yue Zhao, [*Masked Video-Action Prediction*](https://arxiv.org/pdf/2612.29977), `arXiv:2612.29977`, 2026.
