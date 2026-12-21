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

ACTIVE_STATUSES = {"in_progress", "queued", "waiting", "requested", "pending"}


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")


def _safe_int(value, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        body = text[1:] if text[:1] in ("+", "-") else text
        if body.isdigit():
            try:
                return int(text)
            except ValueError:
                return default
    return default


def _parse(ts: str | None):
    if not isinstance(ts, str) or not ts:
        return None
    try:
        parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_github_list(text: str) -> list[dict]:
    data = json.loads(text or "[]", parse_constant=_reject_constant)
    if not isinstance(data, list):
        raise ValueError("expected a JSON list")
    return [item for item in data if isinstance(item, dict)]


def checkpoint_problem(path: Path) -> str | None:
    if path.is_symlink():
        return "checkpoint is a symlink; cannot recover"
    if not path.exists():
        return "checkpoint missing; cannot recover"
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    except (OSError, ValueError) as exc:
        return f"checkpoint unreadable: {exc}"
    if not isinstance(data, dict):
        return "checkpoint incomplete: expected a JSON object"
    required = ("schema_version", "cycle", "status", "next_step", "next_task_id", "last_report", "pending_changes", "updated_at")
    missing = [key for key in required if key not in data]
    if missing:
        return f"checkpoint incomplete: missing {', '.join(missing)}"
    if not isinstance(data.get("cycle"), int) or isinstance(data.get("cycle"), bool):
        return "checkpoint incomplete: cycle must be an integer"
    if not isinstance(data.get("status"), str) or not data["status"].strip():
        return "checkpoint incomplete: status must be a non-empty string"
    if not isinstance(data.get("pending_changes"), list):
        return "checkpoint incomplete: pending_changes must be a list"
    return None


def decide_action(runs: list[dict], open_prs: list[dict], usage: dict, config: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    if isinstance(now, datetime):
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        else:
            now = now.astimezone(timezone.utc)
    runs = [r for r in runs if isinstance(r, dict)] if isinstance(runs, list) else []
    open_prs = [p for p in open_prs if isinstance(p, dict)] if isinstance(open_prs, list) else []
    usage = usage if isinstance(usage, dict) else {}
    config = config if isinstance(config, dict) else {}
    github_cfg = config.get("github") if isinstance(config.get("github"), dict) else {}
    raw_prefix = github_cfg.get("branch_prefix", "research/cycle-")
    prefix = raw_prefix if isinstance(raw_prefix, str) and raw_prefix else "research/cycle-"
    budget_cfg = config.get("budget") if isinstance(config.get("budget"), dict) else {}
    max_cycles = _safe_int(budget_cfg.get("max_cycles_per_day", 12), 12)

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
    daily = usage.get("daily") if isinstance(usage.get("daily"), dict) else {}
    today_usage = daily.get(today) if isinstance(daily.get(today), dict) else {}
    used = _safe_int(today_usage.get("cycles", 0), 0)
    if used >= max_cycles:
        return {"dispatch": False, "reason": f"daily budget exhausted ({used}/{max_cycles})"}
    started_recently = []
    for r in runs:
        created = _parse(r.get("createdAt"))
        if created is not None and now - created < timedelta(hours=1):
            started_recently.append(r)
    if started_recently:
        return {"dispatch": False, "reason": "a research run started within the last hour"}
    return {"dispatch": True, "reason": "loop stalled or last run failed; dispatch research-cycle.yml"}


def _gh(args: list[str], timeout: int = 120) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(["gh"] + args, capture_output=True, text=True, check=False, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 1, "", f"gh command timed out after {timeout}s"
    except OSError as exc:
        return 1, "", f"gh command failed: {exc}"
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(args.root)
    try:
        config = load_json(root / "config" / "omega.json")
        usage = load_json(root / "memory" / "resource_usage.json", {})
    except (OSError, ValueError) as exc:
        print(json.dumps({"dispatch": False, "reason": f"cannot read recovery inputs: {exc}"}))
        return 1
    if not isinstance(config, dict) or not isinstance(usage, dict):
        print(json.dumps({"dispatch": False, "reason": "recovery config and usage must be JSON objects"}))
        return 1
    github_cfg = config.get("github") if isinstance(config.get("github"), dict) else {}
    workflow = github_cfg.get("research_workflow", "research-cycle.yml")
    if not isinstance(workflow, str) or not workflow or any(ch in workflow for ch in "/\\") or ".." in workflow or any(ord(ch) < 32 for ch in workflow):
        print(json.dumps({"dispatch": False, "reason": "invalid github.research_workflow"}))
        return 1
    main_branch = github_cfg.get("main_branch", "main")
    if not isinstance(main_branch, str) or not main_branch.strip():
        print(json.dumps({"dispatch": False, "reason": "invalid github.main_branch"}))
        return 1
    marker_path = root / "memory" / "checkpoint.json"
    problem = checkpoint_problem(marker_path)
    if problem:
        print(json.dumps({"dispatch": False, "reason": problem}))
        return 0

    code_runs, out_runs, err_runs = _gh(["run", "list", "--workflow", workflow, "--limit", "20", "--json", "databaseId,status,conclusion,createdAt,updatedAt,headSha"])
    if code_runs != 0:
        print(json.dumps({"dispatch": False, "reason": f"gh run list failed: {err_runs.strip()[:300]}"}))
        return 1
    try:
        runs = parse_github_list(out_runs)
    except ValueError as exc:
        print(json.dumps({"dispatch": False, "reason": f"invalid gh run list JSON: {exc}"}))
        return 1
    code_prs, out_prs, err_prs = _gh(["pr", "list", "--state", "open", "--limit", "20", "--json", "number,headRefName,createdAt"])
    if code_prs != 0:
        print(json.dumps({"dispatch": False, "reason": f"gh pr list failed: {err_prs.strip()[:300]}"}))
        return 1
    try:
        open_prs = parse_github_list(out_prs)
    except ValueError as exc:
        print(json.dumps({"dispatch": False, "reason": f"invalid gh pr list JSON: {exc}"}))
        return 1
    decision = decide_action(runs, open_prs, usage, config)
    decision["runs_checked"] = len(runs)
    decision["open_prs_checked"] = len(open_prs)
    if decision["dispatch"] and not args.dry_run:
        code, out, err = _gh(["workflow", "run", workflow, "--ref", main_branch, "-f", "mode=auto"])
        decision["dispatched"] = code == 0
        if code != 0:
            decision["dispatch_error"] = (err or out).strip()[:300]
    else:
        decision["dispatched"] = False
    print(json.dumps(decision, indent=2))
    return 0 if decision.get("dispatched") or not decision.get("dispatch") or args.dry_run else 1


if __name__ == "__main__":
    raise SystemExit(main())
