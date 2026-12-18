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


def _gh(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(["gh"] + args, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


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


def find_pr(root: Path, run_id: str | None, pr_json: str | None = None) -> dict:
    config = load_json(root / "config" / "omega.json")
    if pr_json:
        payload = json.loads(Path(pr_json).read_text(encoding="utf-8"))
        prs = payload if isinstance(payload, list) else [payload]
    else:
        code, out, err = _gh(["pr", "list", "--state", "open", "--base", "main", "--limit", "50", "--json", "number,headRefName,headRefOid,body,isCrossRepository,url"])
        if code != 0:
            return {"eligible": False, "errors": [f"gh pr list failed: {err.strip()[:300]}"], "pr_number": None, "head_sha": None}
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
        return {"eligible": False, "errors": ["no open research PR found for this run"], "pr_number": None, "head_sha": None}
    prefix = (config.get("github") or {}).get("branch_prefix", "research/cycle-")
    candidates = [p for p in prs if str(p.get("headRefName", "")).startswith(prefix)]
    if not candidates:
        return {"eligible": False, "errors": ["open PR is not a research branch"], "pr_number": None, "head_sha": None}
    candidates.sort(key=lambda p: int(p.get("number", 0)))
    return validate_pr(candidates[-1], config, run_id)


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
    args = parser.parse_args()
    result = find_pr(Path(args.root), args.run_id, pr_json=args.pr_json)
    _write_github_output({
        "eligible": "true" if result.get("eligible") else "false",
        "pr_number": str(result.get("pr_number") or ""),
        "head_sha": str(result.get("head_sha") or ""),
        "errors": "; ".join(result.get("errors") or [])[:500],
    })
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
