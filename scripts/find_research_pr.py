"""Find and validate the open research PR linked to a research-cycle run.

Used by the read-only find-pr job of auto-merge.yml. Never checks out or runs
PR code. Supports a JSON fixture via --pr-json for tests.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json  # noqa: E402
from scripts.artifact_policy import validate_changed_files  # noqa: E402

AUTOMERGE_LABEL = "automerge"


def _gh(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(["gh"] + args, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def _labels(pr: dict) -> list[str]:
    labels = []
    for item in pr.get("labels") or []:
        if isinstance(item, dict):
            labels.append(str(item.get("name", "")))
        else:
            labels.append(str(item))
    return labels


def validate_automerge_pr(pr: dict, config: dict, head_sha: str | None) -> dict:
    """Validate an opt-in autonomous PR after verification workflow_run success."""
    errors = []
    github_cfg = config.get("github") or {}
    main = github_cfg.get("main_branch", "main")
    if not head_sha:
        errors.append("missing verified head SHA")
    elif pr.get("headRefOid") != head_sha:
        errors.append(f"PR head SHA {pr.get('headRefOid')!r} does not match verified SHA {head_sha!r}")
    if pr.get("baseRefName") not in (None, main):
        errors.append(f"PR base is {pr.get('baseRefName')!r}, expected {main!r}")
    if pr.get("isCrossRepository"):
        errors.append("PR comes from a fork or cross-repository branch")
    state = str(pr.get("state", "")).upper()
    if state and state != "OPEN":
        errors.append(f"PR state is {state}, expected OPEN")
    head_ref = pr.get("headRefName") or ""
    if not head_ref or head_ref == main:
        errors.append(f"head branch {head_ref!r} is not allowed for auto-merge")
    if AUTOMERGE_LABEL not in _labels(pr):
        errors.append(f"PR is missing the {AUTOMERGE_LABEL!r} label")
    files_raw = pr.get("files") or []
    files = [f.get("path") if isinstance(f, dict) else str(f) for f in files_raw]
    if not files:
        errors.append("PR has no changed files")
    return {
        "eligible": len(errors) == 0,
        "errors": errors,
        "pr_number": pr.get("number"),
        "head_sha": pr.get("headRefOid") or pr.get("head_sha"),
        "head_ref": head_ref,
        "url": pr.get("url"),
        "files": files,
        "mode": "automerge",
    }


def validate_pr(pr: dict, config: dict, run_id: str | None) -> dict:
    errors = []
    github_cfg = config.get("github") or {}
    prefix = github_cfg.get("branch_prefix", "research/cycle-")
    main = github_cfg.get("main_branch", "main")
    body = pr.get("body") or ""
    if run_id and f"Run-ID: {run_id}" not in body:
        errors.append(f"PR body does not reference Run-ID {run_id}")
    head_ref = pr.get("headRefName") or ""
    if not head_ref.startswith(prefix):
        errors.append(f"head branch {head_ref!r} does not start with {prefix!r}")
    if pr.get("baseRefName") not in (None, main):
        errors.append(f"PR base is {pr.get('baseRefName')!r}, expected {main!r}")
    if pr.get("isCrossRepository"):
        errors.append("PR comes from a fork or cross-repository branch")
    state = str(pr.get("state", "")).upper()
    if state and state != "OPEN":
        errors.append(f"PR state is {state}, expected OPEN")
    files_raw = pr.get("files") or []
    files = [f.get("path") if isinstance(f, dict) else str(f) for f in files_raw]
    if not files:
        errors.append("PR has no changed files")
    errors.extend(validate_changed_files(files, config))
    return {
        "eligible": len(errors) == 0,
        "errors": errors,
        "pr_number": pr.get("number"),
        "head_sha": pr.get("headRefOid") or pr.get("head_sha"),
        "head_ref": head_ref,
        "url": pr.get("url"),
        "files": files,
    }


def find_pr(
    root: Path,
    run_id: str | None,
    pr_json: str | None = None,
    trigger_workflow: str = "research-cycle",
    event: str | None = None,
    head_sha: str | None = None,
) -> dict:
    config = load_json(root / "config" / "omega.json")
    github_cfg = config.get("github") or {}
    main = github_cfg.get("main_branch", "main")
    mode = "automerge" if trigger_workflow == "verification" else "research"

    if mode == "automerge":
        if event != "pull_request":
            return {"eligible": False, "errors": [f"verification event {event!r} is not a pull request"], "pr_number": None, "head_sha": None, "mode": mode}
        if not head_sha:
            return {"eligible": False, "errors": ["missing verified head SHA"], "pr_number": None, "head_sha": None, "mode": mode}
        if pr_json:
            payload = json.loads(Path(pr_json).read_text(encoding="utf-8"))
            prs = payload if isinstance(payload, list) else [payload]
            if not prs:
                return {"eligible": False, "errors": ["no PR fixture supplied"], "pr_number": None, "head_sha": None, "mode": mode}
            return validate_automerge_pr(prs[0], config, head_sha)
        code, out, err = _gh(["pr", "list", "--state", "open", "--base", main, "--limit", "50", "--json", "number,headRefOid"])
        if code != 0:
            return {"eligible": False, "errors": [f"gh pr list failed: {err.strip()[:300]}"], "pr_number": None, "head_sha": None, "mode": mode}
        listed = json.loads(out or "[]")
        match = next((p for p in listed if p.get("headRefOid") == head_sha), None)
        if match is None:
            return {"eligible": False, "errors": [f"no open PR found for head SHA {head_sha}"], "pr_number": None, "head_sha": None, "mode": mode}
        code, view_out, view_err = _gh(["pr", "view", str(match["number"]), "--json", "number,headRefName,headRefOid,baseRefName,state,files,isCrossRepository,labels,url"])
        if code != 0:
            return {"eligible": False, "errors": [f"gh pr view failed: {(view_err or view_out or '').strip()[:300]}"], "pr_number": None, "head_sha": None, "mode": mode}
        return validate_automerge_pr(json.loads(view_out), config, head_sha)

    if trigger_workflow not in ("research-cycle", "research"):
        return {"eligible": False, "errors": [f"workflow {trigger_workflow!r} is not eligible for research auto-merge"], "pr_number": None, "head_sha": None, "mode": mode}
    if pr_json:
        payload = json.loads(Path(pr_json).read_text(encoding="utf-8"))
        prs = payload if isinstance(payload, list) else [payload]
    else:
        code, out, err = _gh(["pr", "list", "--state", "open", "--base", "main", "--limit", "50", "--json", "number,headRefName,headRefOid,body,isCrossRepository,url"])
        if code != 0:
            return {"eligible": False, "errors": [f"gh pr list failed: {err.strip()[:300]}"], "pr_number": None, "head_sha": None, "mode": mode}
        listed = json.loads(out or "[]")
        marker = f"Run-ID: {run_id}" if run_id else None
        prs = []
        for item in listed:
            if marker and marker not in (item.get("body") or ""):
                continue
            code, view_out, view_err = _gh(["pr", "view", str(item["number"]), "--json", "number,headRefName,headRefOid,baseRefName,state,files,isCrossRepository,body,url"])
            if code != 0:
                continue
            prs.append(json.loads(view_out))
    if not prs:
        return {"eligible": False, "errors": ["no open research PR found for this run"], "pr_number": None, "head_sha": None, "mode": mode}
    prefix = github_cfg.get("branch_prefix", "research/cycle-")
    candidates = [p for p in prs if str(p.get("headRefName", "")).startswith(prefix)]
    if not candidates:
        return {"eligible": False, "errors": ["open PR is not a research branch"], "pr_number": None, "head_sha": None, "mode": mode}
    candidates.sort(key=lambda p: int(p.get("number", 0)))
    result = validate_pr(candidates[-1], config, run_id)
    result["mode"] = mode
    return result


def _write_github_output(values: dict) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if not target:
        return
    with open(target, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            handle.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--pr-json", default=None)
    parser.add_argument("--trigger-workflow", default="research-cycle")
    parser.add_argument("--event", default=None)
    parser.add_argument("--head-sha", default=None)
    args = parser.parse_args()
    result = find_pr(
        Path(args.root),
        args.run_id,
        pr_json=args.pr_json,
        trigger_workflow=args.trigger_workflow,
        event=args.event,
        head_sha=args.head_sha,
    )
    _write_github_output({
        "eligible": "true" if result.get("eligible") else "false",
        "pr_number": str(result.get("pr_number") or ""),
        "head_sha": str(result.get("head_sha") or ""),
        "mode": str(result.get("mode") or "research"),
        "errors": "; ".join(result.get("errors") or [])[:500],
    })
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
