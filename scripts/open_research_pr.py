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


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")
from scripts.artifact_policy import allowed_artifact_file, paths_from_git_status  # noqa: E402


def commit_message_for(cycle: int, task_id: str | None, title: str | None, status: str) -> str:
    if status == "planning":
        return f"checkpoint(agent): cycle-{cycle:04d} planning and successor prompts"
    if status == "failed":
        return f"research(cycle-{cycle:04d}): record failed experiment {task_id or 'unknown'}"[:100]
    base = f"research(cycle-{cycle:04d}): {task_id or ''} {title or ''}".strip()
    return base[:100]


def _safe_int(value, default=None):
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


def _safe_branch_name(prefix, cycle: int) -> str:
    if not isinstance(prefix, str) or not prefix:
        raise ValueError("github.branch_prefix must be a non-empty string")
    if any(ch.isspace() or ord(ch) < 32 for ch in prefix) or any(token in prefix for token in ("..", "~", "^", ":", "?", "*", "[", "\\", "@{", "//")) or prefix.startswith("-"):
        raise ValueError(f"unsafe github.branch_prefix: {prefix!r}")
    branch = f"{prefix}{cycle:04d}"
    if branch.endswith("/") or branch.endswith(".") or branch.endswith(".lock") or "//" in branch or branch.startswith("-"):
        raise ValueError(f"unsafe branch name: {branch!r}")
    if any(not (ch.isalnum() or ch in "._/-") for ch in branch):
        raise ValueError(f"unsafe branch name: {branch!r}")
    if any(part.startswith(".") or part.endswith(".") or part.endswith(".lock") for part in branch.split("/")):
        raise ValueError(f"unsafe branch name: {branch!r}")
    return branch


def pr_body_for(state: dict, meta: dict, run_id: str | None) -> str:
    state = state if isinstance(state, dict) else {}
    meta = meta if isinstance(meta, dict) else {}
    raw_cycle = _safe_int(meta.get("cycle", 0), 0)
    cycle = raw_cycle if raw_cycle is not None else 0
    status = meta.get("status", "completed")
    claims = meta.get("claims")
    if not isinstance(claims, dict):
        claims = {}
    claim_lines = "\n".join(f"| {k} | {v} |" for k, v in sorted(claims.items(), key=lambda item: str(item[0]))) or "| - | - |"
    last = state.get("last_cycle")
    if not isinstance(last, dict):
        last = {}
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


def _run(cmd: list[str], cwd: Path, check: bool = True, capture: bool = True, timeout: float = 120) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=str(cwd), check=check, capture_output=capture, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"command timed out after {timeout}s: {cmd[0]}") from exc
    except OSError as exc:
        raise RuntimeError(f"cannot run {cmd[0]}: {exc}") from exc


def open_pr(root: str | Path, run_id: str | None, dry_run: bool = False) -> dict:
    root = Path(root).resolve()
    try:
        config = load_json(root / "config" / "omega.json")
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    try:
        state = load_json(root / "memory" / "research_state.json", {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read memory/research_state.json: {exc}") from exc
    if state is None:
        state = {}
    if not isinstance(state, dict):
        raise ValueError("memory/research_state.json must contain a JSON object")
    meta_path = root / "memory" / ".last_publish_meta.json"
    try:
        meta = load_json(meta_path, {}) or {}
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read memory/.last_publish_meta.json: {exc}") from exc
    if not isinstance(meta, dict):
        raise ValueError("memory/.last_publish_meta.json must contain a JSON object")
    raw_cycle = meta.get("cycle")
    if raw_cycle in (None, ""):
        raw_cycle = state.get("cycle", 0)
    cycle = _safe_int(raw_cycle, None)
    if cycle is None or cycle < 0:
        raise ValueError(f"invalid cycle: {raw_cycle!r}")
    last_cycle = state.get("last_cycle")
    if not isinstance(last_cycle, dict):
        last_cycle = {}
    status = meta.get("status") or last_cycle.get("status") or "completed"
    if not isinstance(status, str):
        raise ValueError(f"invalid status: {status!r}")
    task_id = meta.get("task_id")
    title = meta.get("title")
    for field, value in (("task_id", task_id), ("title", title)):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"invalid {field}: {value!r}")
    claims = meta.get("claims")
    if claims is not None and not isinstance(claims, dict):
        raise ValueError("invalid claims in publish metadata")
    github_cfg = config.get("github")
    if github_cfg is None:
        github_cfg = {}
    if not isinstance(github_cfg, dict):
        raise ValueError("config github section must be an object")
    prefix = github_cfg.get("branch_prefix", "research/cycle-")
    branch = _safe_branch_name(prefix, cycle)
    message = commit_message_for(cycle, task_id, title, status)

    proc = _run(["git", "status", "--porcelain", "-uall"], root)
    changed = [p for p in paths_from_git_status(proc.stdout or "") if allowed_artifact_file(p, config)]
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
            open_prs = json.loads(existing.stdout or "[]", parse_constant=_reject_constant)
        except (ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("gh pr list returned invalid JSON") from exc
        if not isinstance(open_prs, list):
            raise RuntimeError("gh pr list returned a non-list payload")
        valid_prs = [pr for pr in open_prs if isinstance(pr, dict) and "number" in pr]
        if valid_prs:
            return {"pr": "exists", "number": valid_prs[0]["number"], "url": valid_prs[0].get("url"), "cycle": cycle, "branch": branch}
        if open_prs:
            raise RuntimeError("gh pr list returned malformed PR entries")
    created = _run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", message, "--body", body],
        root,
        check=False,
    )
    if created.returncode != 0:
        raise RuntimeError(f"gh pr create failed: {(created.stderr or created.stdout).strip()[:500]}")
    lines = [line.strip() for line in (created.stdout or "").splitlines() if line.strip()]
    url = lines[-1] if lines else ""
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
