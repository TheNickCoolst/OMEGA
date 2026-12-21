"""Run one autonomous research cycle.

Usage:
    python scripts/run_cycle.py [--root .] [--task-id T-001] [--mode auto|planning]
                                [--llm-mode auto|deterministic|llama_cpp] [--dashboard]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.cycle import run_cycle  # noqa: E402
from orchestrator.state import json_safe, load_json  # noqa: E402


def _llm_backend(root: Path, mode: str):
    try:
        config = load_json(root / "config" / "omega.json")
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    from models.runtime import get_backend

    return get_backend(config, mode=mode)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--mode", choices=["auto", "planning"], default="auto")
    parser.add_argument("--task-id", default=None)
    parser.add_argument("--llm-mode", choices=["auto", "deterministic", "llama_cpp"], default=None)
    parser.add_argument("--force-budget", action="store_true")
    parser.add_argument("--dashboard", action="store_true", help="rebuild dashboard after a completed/planning/failed cycle")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        if not root.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        llm = None if args.llm_mode is None else _llm_backend(root, args.llm_mode)
        summary = run_cycle(
            root,
            mode=args.mode,
            task_id=args.task_id,
            force_budget=args.force_budget,
            llm=llm,
        )
        if args.dashboard and summary.get("status") in ("completed", "planning", "failed"):
            try:
                from scripts.build_dashboard import build_dashboard

                build_dashboard(root)
            except Exception as exc:  # noqa: BLE001
                summary["dashboard_error"] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps(json_safe(summary), indent=2, ensure_ascii=False, allow_nan=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
