#!/usr/bin/env python3
"""Reproduce the exact Oracle-Skydive theoretical upper-bound curves across PhysWall-Bench Axes 0-3.

Usage:
    MUJOCO_GL=egl python -m physwall_bench.eval_oracle_skydive --episodes 50 --out results/oracle_skydive_repro.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

from physwall_bench.tasks import (
    IceCliffSafetyEnv,
    MuJoCoBlindCartPoleEnv,
    MuJoCoCartPoleSwingupEnv,
    MuJoCoPendulumSwingupEnv,
    QuasiStaticTwoRoomEnv,
    eval_oracle_skydive_latency,
    expert_icecliff_mpc,
    oracle_skydive_cartpole,
    oracle_skydive_icecliff_reactive,
    oracle_skydive_pendulum,
    oracle_skydive_tworoom,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Idealized Zero-Perception-Error Oracle-Skydive on PhysWall-Bench.")
    parser.add_argument("--episodes", type=int, default=50, help="Number of held-out evaluation seeds (starting at 1000).")
    parser.add_argument("--out", type=str, default="results/oracle_skydive_repro.json", help="Output JSON path.")
    args = parser.parse_args()

    seeds = list(range(1000, 1000 + args.episodes))
    out: dict = {"eval_seeds": [seeds[0], seeds[-1], len(seeds)]}

    print(f"=== PhysWall-Bench: Oracle-Skydive Theoretical Upper-Bound Evaluation ({len(seeds)} held-out seeds) ===")

    print("\n[Axis 0] T0 Quasi-Static TwoRoom Calibration...")
    out["T0_quasistatic_tworoom"] = [
        eval_oracle_skydive_latency(QuasiStaticTwoRoomEnv, lambda: oracle_skydive_tworoom, seeds, dt)
        for dt in [0, 100, 200, 300, 500]
    ]
    for r in out["T0_quasistatic_tworoom"]:
        print(f"  dt={r['latency_ms']:3d}ms -> SR={r['success_rate']:5.1f}%")

    print("\n[Axis 1a] T1a Real MuJoCo Pendulum-Swingup (dt=20ms)...")
    out["T1a_mujoco_pendulum_swingup"] = [
        eval_oracle_skydive_latency(MuJoCoPendulumSwingupEnv, lambda: oracle_skydive_pendulum, seeds, dt)
        for dt in [0, 20, 40, 80, 120, 160, 200, 300]
    ]
    for r in out["T1a_mujoco_pendulum_swingup"]:
        print(f"  dt={r['latency_ms']:3d}ms -> SR={r['success_rate']:5.1f}%")

    print("\n[Axis 1b] T1b Real MuJoCo CartPole-Swingup (dt=10ms)...")
    out["T1b_mujoco_cartpole_swingup"] = [
        eval_oracle_skydive_latency(MuJoCoCartPoleSwingupEnv, lambda: oracle_skydive_cartpole, seeds, dt)
        for dt in [0, 20, 40, 60, 80, 100, 150, 200, 300]
    ]
    for r in out["T1b_mujoco_cartpole_swingup"]:
        print(f"  dt={r['latency_ms']:3d}ms -> SR={r['success_rate']:5.1f}%")

    print("\n[Axis 2] T2 Real MuJoCo Blind-CartPole (0 ms latency, transient camera blackout)...")
    t2_rows = []
    for bo in [0, 100, 200, 300, 400]:
        r = eval_oracle_skydive_latency(lambda b=bo: MuJoCoBlindCartPoleEnv(blackout_ms=float(b)), lambda: oracle_skydive_cartpole, seeds, 0)
        r["blackout_ms"] = bo
        t2_rows.append(r)
        print(f"  blackout={bo:3d}ms (0ms latency) -> SR={r['success_rate']:5.1f}%")
    out["T2_mujoco_blind_cartpole"] = t2_rows

    print("\n[Axis 3] T3 High-Inertia Fragile Ice-Cliff Safety Corridor (dt=20ms)...")
    out["T3_icecliff_safety"] = {
        "oracle_skydive_reactive_0ms": eval_oracle_skydive_latency(IceCliffSafetyEnv, lambda: oracle_skydive_icecliff_reactive, seeds, 0, pass_env_to_policy=True),
        "oracle_skydive_reactive_200ms": eval_oracle_skydive_latency(IceCliffSafetyEnv, lambda: oracle_skydive_icecliff_reactive, seeds, 200, pass_env_to_policy=True),
        "oracle_mpc_0ms": eval_oracle_skydive_latency(IceCliffSafetyEnv, lambda: expert_icecliff_mpc, seeds, 0, pass_env_to_policy=True),
        "oracle_mpc_200ms": eval_oracle_skydive_latency(IceCliffSafetyEnv, lambda: expert_icecliff_mpc, seeds, 200, pass_env_to_policy=True),
    }
    for k, r in out["T3_icecliff_safety"].items():
        print(f"  {k:32s} -> SR={r['success_rate']:5.1f}% (Crash={r['crash_rate']:5.1f}%)")

    p = Path(args.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=2))
    print(f"\nSaved Oracle-Skydive results -> {p}")


if __name__ == "__main__":
    main()
