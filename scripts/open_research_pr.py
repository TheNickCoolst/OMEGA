"""Commit applied research artefacts to a research branch and open a PR.

Runs only in the trusted publish job (contents: write, pull-requests: write).
It never executes artifact code. Uses GH_TOKEN and git credentials from the
trusted checkout.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json  # noqa: E402
from scripts.artifact_policy import allowed_artifact_file, paths_from_git_status  # noqa: E402


def commit_message_for(cycle: int, task_id: str | None, title: str | None, status: str) -> str:
    if status == "planning":
        return f"checkpoint(agent): cycle-{cycle:04d} planning and successor prompts"
    if status == "failed":
        return f"research(cycle-{cycle:04d}): record failed experiment {task_id or 'unknown'}"[:100]
    base = f"research(cycle-{cycle:04d}): {task_id or ''} {title or ''}".strip()
    return base[:100]


def pr_body_for(state: dict, meta: dict, run_id: str | None) -> str:
    cycle = int(meta.get("cycle", 0))
    status = meta.get("status", "completed")
    claims = meta.get("claims") or {}
    claim_lines = "\n".join(f"| {k} | {v} |" for k, v in sorted(claims.items())) or "| - | - |"
    last = state.get("last_cycle") or {}
    return f"""## PROJECT OMEGA research cycle {cycle:04d}

Run-ID: {run_id or 'local'}

- Cycle: {cycle}
- Status: **{status}**
- Task: {meta.get('task_id') or 'n/a'} - {meta.get('title') or 'planning cycle'}
- Report: `{last.get('report', 'n/a')}`
- Next task: {state.get('next_task_id') or 'none'}

| Claim | Verified status |
| --- | --- |
{claim_lines}

### What the auto-merge checks

1. Only allowlisted research data changed (memory, reports, prompts/generated, hypotheses, theories, failures, dashboard/index.html, dashboard/data.json).
2. The exact PR head SHA is re-verified by `scripts/verify_all.py --skip-lean` in a read-only job.
3. The merge job checks the head SHA again and merges without checking out PR code.

A passed check is not a physical theory. See SCIENTIFIC_STANDARDS.md.
"""


def _run(cmd: list[str], cwd: Path, check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), check=check, capture_output=capture, text=True)


def open_pr(root: str | Path, run_id: str | None, dry_run: bool = False) -> dict:
    root = Path(root).resolve()
    config = load_json(root / "config" / "omega.json")
    state = load_json(root / "memory" / "research_state.json", {})
    meta_path = root / "memory" / ".last_publish_meta.json"
    meta = load_json(meta_path, {}) or {}
    cycle = int(meta.get("cycle") or state.get("cycle", 0))
    status = meta.get("status") or (state.get("last_cycle") or {}).get("status") or "completed"
    task_id = meta.get("task_id")
    title = meta.get("title")
    prefix = (config.get("github") or {}).get("branch_prefix", "research/cycle-")
    branch = f"{prefix}{cycle:04d}"
    message = commit_message_for(cycle, task_id, title, status)

    proc = _run(["git", "status", "--porcelain", "-uall"], root)
    changed = [p for p in paths_from_git_status(proc.stdout) if allowed_artifact_file(p, config)]
    # staged/untracked publication metadata is not committed
    changed = [p for p in changed if not p.startswith("memory/.last_publish_meta")]
    if not changed:
        return {"pr": "skipped", "reason": "no allowlisted changes to publish", "cycle": cycle, "branch": branch}

    body = pr_body_for(state, meta, run_id)
    if dry_run:
        return {"pr": "dry_run", "cycle": cycle, "branch": branch, "message": message, "files": changed, "body_preview": body[:300]}

    _run(["git", "config", "user.name", "omega-bot"], root)
    _run(["git", "config", "user.email", "omega-bot@users.noreply.github.com"], root)
    _run(["git", "checkout", "-B", branch], root)
    _run(["git", "add", "--"] + changed, root)
    commit = _run(["git", "commit", "-m", message], root, check=False)
    if commit.returncode != 0:
        return {"pr": "skipped", "reason": f"git commit failed: {(commit.stderr or commit.stdout).strip()[:300]}", "cycle": cycle, "branch": branch}
    pushed = _run(["git", "push", "-u", "origin", branch], root, check=False)
    if pushed.returncode != 0:
        raise RuntimeError(f"git push failed: {(pushed.stderr or pushed.stdout).strip()[:500]}")

    existing = _run(["gh", "pr", "list", "--head", branch, "--state", "open", "--json", "number,url"], root, check=False)
    if existing.returncode == 0:
        try:
            open_prs = json.loads(existing.stdout or "[]")
        except json.JSONDecodeError:
            open_prs = []
        if open_prs:
            return {"pr": "exists", "number": open_prs[0]["number"], "url": open_prs[0].get("url"), "cycle": cycle, "branch": branch}
    created = _run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", message, "--body", body],
        root,
        check=False,
    )
    if created.returncode != 0:
        raise RuntimeError(f"gh pr create failed: {(created.stderr or created.stdout).strip()[:500]}")
    url = (created.stdout or "").strip().splitlines()[-1] if created.stdout else ""
    return {"pr": "created", "url": url, "cycle": cycle, "branch": branch, "message": message, "files": changed}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = open_pr(args.root, args.run_id, dry_run=args.dry_run)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"pr": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
