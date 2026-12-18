"""Recovery logic: detect a stalled research loop and dispatch one cycle.

Rules (see FREEPATH_POLICY.md):
- Skip if a research-cycle run is in progress.
- Skip if an open research PR awaits auto-merge.
- Skip if the last successful cycle is less than 150 minutes old.
- Skip if the daily budget is exhausted or a research run started within the last hour.
- Otherwise dispatch research-cycle.yml once via workflow_dispatch.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json  # noqa: E402
from scripts.artifact_policy import validate_changed_files  # noqa: E402

ACTIVE_STATUSES = {"in_progress", "queued", "waiting", "requested", "pending"}


def _parse(ts: str | None):
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def decide_action(runs: list[dict], open_prs: list[dict], usage: dict, config: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    github_cfg = config.get("github") or {}
    prefix = github_cfg.get("branch_prefix", "research/cycle-")
    max_cycles = int((config.get("budget") or {}).get("max_cycles_per_day", 12))

    active = [r for r in runs if str(r.get("status", "")).lower() in ACTIVE_STATUSES]
    if active:
        return {"dispatch": False, "reason": f"research run already active ({active[0].get('status')})"}
    research_prs = [p for p in open_prs if str(p.get("headRefName", "")).startswith(prefix)]
    if research_prs:
        return {"dispatch": False, "reason": f"open research PR #{research_prs[0].get('number')} awaiting auto-merge"}
    successes = [r for r in runs if str(r.get("conclusion", "")).lower() == "success"]
    success_times = [t for t in (_parse(r.get("updatedAt") or r.get("createdAt")) for r in successes) if t]
    if success_times and now - max(success_times) < timedelta(minutes=150):
        return {"dispatch": False, "reason": "recent successful research cycle (<150 min)"}
    today = now.date().isoformat()
    used = int((usage.get("daily") or {}).get(today, {}).get("cycles", 0))
    if used >= max_cycles:
        return {"dispatch": False, "reason": f"daily budget exhausted ({used}/{max_cycles})"}
    started_recently = [
        r for r in runs
        if (_parse(r.get("createdAt")) is not None and now - _parse(r.get("createdAt")) < timedelta(hours=1))
    ]
    if started_recently:
        return {"dispatch": False, "reason": "a research run started within the last hour"}
    return {"dispatch": True, "reason": "loop stalled or last run failed; dispatch research-cycle.yml"}


def _gh(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(["gh"] + args, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(args.root)
    config = load_json(root / "config" / "omega.json")
    usage = load_json(root / "memory" / "resource_usage.json", {})
    workflow = (config.get("github") or {}).get("research_workflow", "research-cycle.yml")
    marker_path = root / "memory" / "checkpoint.json"
    if not marker_path.exists():
        print(json.dumps({"dispatch": False, "reason": "checkpoint missing; cannot recover"}))
        return 0

    code_runs, out_runs, err_runs = _gh(["run", "list", "--workflow", workflow, "--limit", "20", "--json", "databaseId,status,conclusion,createdAt,updatedAt,headSha"])
    if code_runs != 0:
        print(json.dumps({"dispatch": False, "reason": f"gh run list failed: {err_runs.strip()[:300]}"}))
        return 1
    runs = json.loads(out_runs or "[]")
    code_prs, out_prs, err_prs = _gh(["pr", "list", "--state", "open", "--limit", "20", "--json", "number,headRefName,createdAt"])
    if code_prs != 0:
        print(json.dumps({"dispatch": False, "reason": f"gh pr list failed: {err_prs.strip()[:300]}"}))
        return 1
    open_prs = json.loads(out_prs or "[]")
    decision = decide_action(runs, open_prs, usage, config)
    decision["runs_checked"] = len(runs)
    decision["open_prs_checked"] = len(open_prs)
    if decision["dispatch"] and not args.dry_run:
        code, out, err = _gh(["workflow", "run", workflow, "--ref", "main", "-f", "mode=auto"])
        decision["dispatched"] = code == 0
        if code != 0:
            decision["dispatch_error"] = (err or out).strip()[:300]
    else:
        decision["dispatched"] = False
    print(json.dumps(decision, indent=2))
    return 0 if decision.get("dispatched") or not decision.get("dispatch") or args.dry_run else 1


if __name__ == "__main__":
    raise SystemExit(main())
