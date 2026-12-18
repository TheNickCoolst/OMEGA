"""Run a bounded numerical simulation (used by simulation.yml and locally)."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations import lqc_numeric, spectral_dimension  # noqa: E402


def run_simulation(experiment: str, seed: int) -> dict:
    out = {
        "experiment": experiment,
        "seed": seed,
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", choices=["all", "spectral_dimension", "lqc_bounce"], default="all")
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--out", default=str(ROOT / "reports" / "simulation-result.json"))
    args = parser.parse_args()
    result = run_simulation(args.experiment, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    summary = {"out": str(out), "experiment": args.experiment, "seed": args.seed}
    if "spectral_dimension" in result:
        lat = result["spectral_dimension"]["lattices"]
        summary["lattice_d_s"] = {k: round(v["d_s"], 4) for k, v in lat.items()}
        summary["er_window_spread"] = round(result["spectral_dimension"]["er_control"]["window_spread"], 4)
    if "lqc_bounce" in result:
        summary["lqc_max_relative_error"] = result["lqc_bounce"]["max_relative_error_vs_analytic"]
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
