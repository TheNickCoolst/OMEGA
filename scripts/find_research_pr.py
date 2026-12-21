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
from scripts.artifact_policy import normalize_rel, validate_changed_files  # noqa: E402

AUTOMERGE_LABEL = "automerge"
GH_TIMEOUT = 120


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")


def _gh(args: list[str], timeout: int = GH_TIMEOUT) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(["gh"] + args, capture_output=True, text=True, check=False, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 1, "", f"gh command timed out after {timeout}s"
    except OSError as exc:
        return 1, "", f"gh command failed: {exc}"
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _error(errors: list[str], mode: str) -> dict:
    return {"eligible": False, "errors": errors, "pr_number": None, "head_sha": None, "mode": mode}


def _github_cfg(config) -> dict:
    if not isinstance(config, dict):
        return {}
    github = config.get("github")
    return github if isinstance(github, dict) else {}


def _config_str(github_cfg: dict, key: str, default: str) -> str | None:
    value = github_cfg.get(key, default)
    if not isinstance(value, str) or not value.strip():
        return None
    return value


def _labels(pr: dict) -> list[str]:
    raw = pr.get("labels")
    if not isinstance(raw, list):
        return []
    labels = []
    for item in raw:
        if isinstance(item, dict):
            labels.append(str(item.get("name", "")))
        elif isinstance(item, str):
            labels.append(item)
    return labels


def _files(pr: dict) -> list:
    raw = pr.get("files")
    if not isinstance(raw, list):
        return []
    files = []
    for item in raw:
        if isinstance(item, dict):
            files.append(item.get("path"))
        elif isinstance(item, str):
            files.append(item)
    return files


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


def _load_prs(pr_json: str) -> tuple[list[dict] | None, str | None]:
    path = Path(pr_json)
    if path.is_symlink():
        return None, f"cannot read PR fixture: refusing symlink path: {path.name}"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    except (OSError, ValueError) as exc:
        return None, f"cannot read PR fixture: {exc}"
    raw = payload if isinstance(payload, list) else [payload]
    return [item for item in raw if isinstance(item, dict)], None


def _parse_gh_prs(out: str) -> tuple[list[dict] | None, str | None]:
    try:
        payload = json.loads(out or "[]", parse_constant=_reject_constant)
    except ValueError as exc:
        return None, f"gh returned invalid JSON: {exc}"
    if not isinstance(payload, list):
        return None, "gh pr list did not return a JSON array"
    return [item for item in payload if isinstance(item, dict)], None


def validate_automerge_pr(pr: dict, config: dict, head_sha: str | None) -> dict:
    """Validate an opt-in autonomous PR after verification workflow_run success."""
    if not isinstance(pr, dict):
        return {"eligible": False, "errors": ["PR payload must be a JSON object"], "pr_number": None, "head_sha": None, "mode": "automerge"}
    errors = []
    github_cfg = _github_cfg(config)
    main = _config_str(github_cfg, "main_branch", "main") or "main"
    if not isinstance(head_sha, str) or not head_sha:
        errors.append("missing verified head SHA")
    elif pr.get("headRefOid") != head_sha:
        errors.append(f"PR head SHA {pr.get('headRefOid')!r} does not match verified SHA {head_sha!r}")
    if pr.get("baseRefName") != main:
        errors.append(f"PR base is {pr.get('baseRefName')!r}, expected {main!r}")
    if pr.get("isCrossRepository"):
        errors.append("PR comes from a fork or cross-repository branch")
    state = str(pr.get("state", "")).upper()
    if state != "OPEN":
        errors.append(f"PR state is {state or None!r}, expected OPEN")
    raw_head_ref = pr.get("headRefName")
    head_ref = raw_head_ref if isinstance(raw_head_ref, str) else ""
    if not head_ref or head_ref == main:
        errors.append(f"head branch {head_ref!r} is not allowed for auto-merge")
    if AUTOMERGE_LABEL not in _labels(pr):
        errors.append(f"PR is missing the {AUTOMERGE_LABEL!r} label")
    raw_files = pr.get("files")
    if not isinstance(raw_files, list):
        errors.append("PR files payload must be a list")
        files = []
    else:
        files = _files(pr)
        if len(files) != len(raw_files) or any(not isinstance(path, str) or not path for path in files):
            errors.append("PR files payload contains malformed entries")
        for path in files:
            if isinstance(path, str) and path:
                try:
                    normalize_rel(path)
                except ValueError as exc:
                    errors.append(str(exc))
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
    if not isinstance(pr, dict):
        return {"eligible": False, "errors": ["PR payload must be a JSON object"], "pr_number": None, "head_sha": None, "mode": "research"}
    errors = []
    github_cfg = _github_cfg(config)
    prefix = _config_str(github_cfg, "branch_prefix", "research/cycle-") or "research/cycle-"
    main = _config_str(github_cfg, "main_branch", "main") or "main"
    raw_body = pr.get("body")
    body = raw_body if isinstance(raw_body, str) else ""
    if run_id and f"Run-ID: {run_id}" not in body:
        errors.append(f"PR body does not reference Run-ID {run_id}")
    raw_head_ref = pr.get("headRefName")
    head_ref = raw_head_ref if isinstance(raw_head_ref, str) else ""
    if not head_ref.startswith(prefix):
        errors.append(f"head branch {head_ref!r} does not start with {prefix!r}")
    if pr.get("baseRefName") != main:
        errors.append(f"PR base is {pr.get('baseRefName')!r}, expected {main!r}")
    if pr.get("isCrossRepository"):
        errors.append("PR comes from a fork or cross-repository branch")
    state = str(pr.get("state", "")).upper()
    if state != "OPEN":
        errors.append(f"PR state is {state or None!r}, expected OPEN")
    files = _files(pr)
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
    mode = "automerge" if trigger_workflow == "verification" else "research"
    try:
        config = load_json(Path(root) / "config" / "omega.json", {})
    except (OSError, ValueError) as exc:
        return _error([f"cannot read config/omega.json: {exc}"], mode)
    if not isinstance(config, dict):
        return _error(["config/omega.json must contain a JSON object"], mode)
    github_cfg = _github_cfg(config)
    main = _config_str(github_cfg, "main_branch", "main")
    prefix = _config_str(github_cfg, "branch_prefix", "research/cycle-")
    if main is None:
        return _error(["config github.main_branch must be a non-empty string"], mode)
    if prefix is None:
        return _error(["config github.branch_prefix must be a non-empty string"], mode)

    if mode == "automerge":
        if event != "pull_request":
            return _error([f"verification event {event!r} is not a pull request"], mode)
        if not head_sha:
            return _error(["missing verified head SHA"], mode)
        if pr_json:
            prs, problem = _load_prs(pr_json)
            if problem:
                return _error([problem], mode)
            if not prs:
                return _error(["no PR fixture supplied"], mode)
            return validate_automerge_pr(prs[0], config, head_sha)
        code, out, err = _gh(["pr", "list", "--state", "open", "--base", main, "--limit", "50", "--json", "number,headRefOid"])
        if code != 0:
            return _error([f"gh pr list failed: {err.strip()[:300]}"], mode)
        listed, problem = _parse_gh_prs(out)
        if problem:
            return _error([problem], mode)
        match = next((p for p in listed if p.get("headRefOid") == head_sha), None)
        if match is None:
            return _error([f"no open PR found for head SHA {head_sha}"], mode)
        if match.get("number") is None:
            return _error(["matched PR is missing a number"], mode)
        code, view_out, view_err = _gh(["pr", "view", str(match["number"]), "--json", "number,headRefName,headRefOid,baseRefName,state,files,isCrossRepository,labels,url"])
        if code != 0:
            return _error([f"gh pr view failed: {(view_err or view_out or '').strip()[:300]}"], mode)
        try:
            pr = json.loads(view_out, parse_constant=_reject_constant)
        except ValueError as exc:
            return _error([f"gh pr view returned invalid JSON: {exc}"], mode)
        return validate_automerge_pr(pr, config, head_sha)

    if trigger_workflow not in ("research-cycle", "research"):
        return _error([f"workflow {trigger_workflow!r} is not eligible for research auto-merge"], mode)
    if pr_json:
        prs, problem = _load_prs(pr_json)
        if problem:
            return _error([problem], mode)
    else:
        code, out, err = _gh(["pr", "list", "--state", "open", "--base", main, "--limit", "50", "--json", "number,headRefName,headRefOid,body,isCrossRepository,url"])
        if code != 0:
            return _error([f"gh pr list failed: {err.strip()[:300]}"], mode)
        listed, problem = _parse_gh_prs(out)
        if problem:
            return _error([problem], mode)
        marker = f"Run-ID: {run_id}" if run_id else None
        prs = []
        for item in listed:
            if marker and marker not in (item.get("body") if isinstance(item.get("body"), str) else ""):
                continue
            if item.get("number") is None:
                continue
            code, view_out, view_err = _gh(["pr", "view", str(item["number"]), "--json", "number,headRefName,headRefOid,baseRefName,state,files,isCrossRepository,body,url"])
            if code != 0:
                continue
            try:
                viewed = json.loads(view_out, parse_constant=_reject_constant)
            except ValueError:
                continue
            if isinstance(viewed, dict):
                prs.append(viewed)
    if not prs:
        return _error(["no open research PR found for this run"], mode)
    candidates = [p for p in prs if isinstance(p.get("headRefName"), str) and p.get("headRefName", "").startswith(prefix)]
    if not candidates:
        return _error(["open PR is not a research branch"], mode)
    candidates.sort(key=lambda p: _safe_int(p.get("number", 0), 0))
    result = validate_pr(candidates[-1], config, run_id)
    result["mode"] = mode
    return result


def _write_github_output(values: dict) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if not target:
        return
    with open(target, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            text = str(value).replace("\r", " ").replace("\n", " ")
            handle.write(f"{key}={text}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--pr-json", default=None)
    parser.add_argument("--trigger-workflow", default="research-cycle")
    parser.add_argument("--event", default=None)
    parser.add_argument("--head-sha", default=None)
    args = parser.parse_args()
    try:
        result = find_pr(
            Path(args.root),
            args.run_id,
            pr_json=args.pr_json,
            trigger_workflow=args.trigger_workflow,
            event=args.event,
            head_sha=args.head_sha,
        )
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"eligible": False, "errors": [f"{type(exc).__name__}: {exc}"]}, indent=2))
        return 1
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
