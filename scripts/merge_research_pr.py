"""Merge a verified research PR without checking out PR code.

Runs only in the trusted merge job (contents: write, pull-requests: write,
actions: write). Confirms that the PR head SHA still equals the verified SHA,
re-validates the file allowlist, merges, and dispatches verification and
dashboard workflows on main.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json  # noqa: E402
from scripts.artifact_policy import validate_changed_files  # noqa: E402


def _gh(args: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["gh"] + args, capture_output=True, text=True, check=False, timeout=timeout)


def _labels(pr: dict) -> list[str]:
    labels = []
    for item in pr.get("labels") or []:
        if isinstance(item, dict):
            labels.append(str(item.get("name", "")))
        else:
            labels.append(str(item))
    return labels


def merge_pr(
    root: Path,
    pr_number: int,
    expected_sha: str,
    run_id: str | None,
    dry_run: bool = False,
    mode: str = "research",
) -> dict:
    config = load_json(root / "config" / "omega.json")
    github_cfg = config.get("github") or {}
    prefix = github_cfg.get("branch_prefix", "research/cycle-")
    main = github_cfg.get("main_branch", "main")

    view = _gh(["pr", "view", str(pr_number), "--json", "number,headRefName,headRefOid,baseRefName,state,files,mergeable,isCrossRepository,body,url,labels"])
    if view.returncode != 0:
        raise RuntimeError(f"gh pr view failed: {(view.stderr or view.stdout).strip()[:300]}")
    pr = json.loads(view.stdout)
    errors = []
    head_sha = pr.get("headRefOid") or ""
    if not expected_sha or head_sha != expected_sha:
        errors.append(f"PR head SHA changed: expected {expected_sha}, found {head_sha}")
    if pr.get("baseRefName") != main:
        errors.append(f"PR base is {pr.get('baseRefName')!r}, expected {main!r}")
    if str(pr.get("state", "")).upper() != "OPEN":
        errors.append(f"PR state is {pr.get('state')!r}")
    if pr.get("isCrossRepository"):
        errors.append("PR is from a fork/cross-repository branch")
    head_ref = str(pr.get("headRefName", ""))
    files = [f.get("path") if isinstance(f, dict) else str(f) for f in (pr.get("files") or [])]
    if mode == "research":
        if not head_ref.startswith(prefix):
            errors.append(f"head branch {head_ref!r} is not a research branch")
        errors.extend(validate_changed_files(files, config))
    elif mode == "automerge":
        if not head_ref or head_ref == main:
            errors.append(f"head branch {head_ref!r} is not allowed for auto-merge")
        if "automerge" not in _labels(pr):
            errors.append("PR is missing the 'automerge' label")
        if not files:
            errors.append("PR has no changed files")
    else:
        errors.append(f"unknown merge mode {mode!r}")
    if errors:
        return {"merged": False, "errors": errors, "pr_number": pr_number, "head_sha": head_sha, "mode": mode}
    if dry_run:
        return {"merged": False, "dry_run": True, "pr_number": pr_number, "head_sha": head_sha, "files": files, "title": head_ref, "mode": mode}

    # Confirm mergeability right before merging; retry transient states.
    last_err = ""
    for attempt in range(3):
        merge = _gh(["pr", "merge", str(pr_number), "--squash", "--delete-branch"], timeout=180)
        if merge.returncode == 0:
            break
        last_err = (merge.stderr or merge.stdout).strip()[:500]
        time.sleep(10)
    else:
        return {"merged": False, "errors": [f"gh pr merge failed after 3 attempts: {last_err}"], "pr_number": pr_number, "head_sha": head_sha}

    dispatched = {}
    for workflow in ("verification.yml", "dashboard.yml"):
        code = _gh(["workflow", "run", workflow, "--ref", main])
        dispatched[workflow] = "dispatched" if code.returncode == 0 else f"dispatch failed: {(code.stderr or code.stdout).strip()[:200]}"
    return {
        "merged": True,
        "pr_number": pr_number,
        "head_sha": head_sha,
        "branch": pr.get("headRefName"),
        "run_id": run_id,
        "mode": mode,
        "dispatched": dispatched,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--pr-number", type=int, required=True)
    parser.add_argument("--expected-sha", required=True)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--mode", choices=["research", "automerge"], default="research")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = merge_pr(Path(args.root), args.pr_number, args.expected_sha, args.run_id, dry_run=args.dry_run, mode=args.mode)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"merged": False, "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0 if result.get("merged") or result.get("dry_run") else 1


if __name__ == "__main__":
    raise SystemExit(main())
