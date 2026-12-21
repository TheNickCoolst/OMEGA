"""Run a bounded numerical simulation (used by simulation.yml and locally)."""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import json_safe, save_json_atomic
from simulations import lqc_numeric, spectral_dimension

EXPERIMENTS = ("all", "spectral_dimension", "lqc_bounce")


def run_simulation(experiment: str, seed: int) -> dict:
    if experiment not in EXPERIMENTS:
        raise ValueError(f"unknown simulation experiment: {experiment!r}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"seed must be an integer, got {seed!r}")  # noqa: TRY004
    if seed < 0:
        raise ValueError(f"seed must be a non-negative integer, got {seed!r}")
    out = {
        "experiment": experiment,
        "seed": seed,
        "timestamp": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "bounded": True,
    }
    if experiment in ("all", "spectral_dimension"):
        suite = spectral_dimension.run_default_suite()
        if seed != 20261218:
            suite["er_control"] = spectral_dimension.er_graph_control(seed=seed)
            suite["seed_override"] = seed
        out["spectral_dimension"] = suite
    if experiment in ("all", "lqc_bounce"):
        out["lqc_bounce"] = lqc_numeric.solve_bounce()
    return out


def _finite_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _output_path(raw: str) -> Path:
    out = Path(raw)
    if out.is_symlink():
        raise ValueError("output path must not be a symlink")
    if out.exists() and out.is_dir():
        raise ValueError("output path must be a file, not a directory")
    if out.parent.is_symlink():
        raise ValueError("output directory must not be a symlink")
    if out.parent.exists() and not out.parent.is_dir():
        raise ValueError("output directory is not a directory")
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", choices=list(EXPERIMENTS), default="all")
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--out", default=str(ROOT / "reports" / "simulation-result.json"))
    args = parser.parse_args()
    try:
        result = run_simulation(args.experiment, args.seed)
        if not isinstance(result, dict):
            raise TypeError("simulation returned a non-object result")
        out = _output_path(args.out)
        save_json_atomic(out, result)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    summary = {"out": str(out), "experiment": args.experiment, "seed": args.seed}
    suite = result.get("spectral_dimension")
    if isinstance(suite, dict):
        lattices = suite.get("lattices")
        if isinstance(lattices, dict):
            summary["lattice_d_s"] = {
                k: round(v["d_s"], 4) for k, v in lattices.items()
                if isinstance(v, dict) and _finite_number(v.get("d_s"))
            }
        er_control = suite.get("er_control")
        if isinstance(er_control, dict) and _finite_number(er_control.get("window_spread")):
            summary["er_window_spread"] = round(er_control["window_spread"], 4)
    bounce = result.get("lqc_bounce")
    if isinstance(bounce, dict):
        summary["lqc_max_relative_error"] = bounce.get("max_relative_error_vs_analytic")
    print(json.dumps(json_safe(summary), indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
