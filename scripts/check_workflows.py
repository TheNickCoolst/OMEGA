"""Validate GitHub Actions workflows against the FreePath security rules.

This is a structural validator, not a substitute for running the workflows on
GitHub. It checks YAML syntax, triggers, permissions, resource limits and the
separation between read-only research jobs and write jobs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_WORKFLOWS = [
    "research-cycle.yml",
    "verification.yml",
    "tests.yml",
    "formal-proofs.yml",
    "simulation.yml",
    "auto-merge.yml",
    "recovery.yml",
    "dashboard.yml",
]
WRITE_PERMS = {"write", "write-all"}
FORBIDDEN_COMMANDS_IN_WRITE_JOBS = ("run_cycle.py", "verify_all.py", "pytest", "experiments/")


def _mapping(value) -> dict:
    return value if isinstance(value, dict) else {}


def _read_and_parse(path: Path):
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, None, f"cannot read workflow: {exc}"
    try:
        data = yaml.safe_load(text)
    except Exception as exc:  # noqa: BLE001
        return text, None, f"invalid YAML: {exc}"
    if not isinstance(data, dict):
        return text, None, "workflow root is not a mapping"
    return text, data, None


def _on(data: dict):
    if "on" in data:
        return data["on"]
    if True in data:  # PyYAML YAML 1.1 parses the bare key `on` as boolean True
        return data[True]
    return None


def _triggers(on_block) -> set[str]:
    if isinstance(on_block, str):
        return {on_block}
    if isinstance(on_block, list):
        return set(on_block)
    if isinstance(on_block, dict):
        return set(on_block.keys())
    return set()


def _perms(job: dict, top: dict) -> dict:
    value = job.get("permissions", top.get("permissions", {})) or {}
    return value if isinstance(value, dict) else {}


def _has_write(perms: dict) -> bool:
    return any(v == "write" for v in perms.values())


def validate_workflow(path: Path) -> list[str]:
    errors: list[str] = []
    text, data, problem = _read_and_parse(path)
    if text is None:
        return [problem or "cannot read workflow"]
    if "${{ secrets." in text or "secrets." in text:
        errors.append("uses repository secrets (forbidden by FreePath policy)")
    if "pull_request_target" in text:
        errors.append("uses pull_request_target (forbidden)")
    if "write-all" in text:
        errors.append("uses write-all permissions (forbidden)")
    if data is None:
        return errors + [problem or "invalid workflow"]
    on_block = _on(data)
    triggers = _triggers(on_block)
    if not triggers:
        errors.append("missing `on` triggers")
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return errors + ["missing jobs"]
    top_perms = data.get("permissions", {})
    if isinstance(top_perms, str) and top_perms == "write-all":
        errors.append("top-level permissions are write-all")

    for name, job in jobs.items():
        if not isinstance(job, dict):
            errors.append(f"job {name} is not a mapping")
            continue
        runs_on = job.get("runs-on")
        if runs_on != "ubuntu-latest":
            errors.append(f"job {name}: runs-on must be ubuntu-latest (got {runs_on!r})")
        timeout = job.get("timeout-minutes")
        if not isinstance(timeout, int) or timeout <= 0 or timeout > 30:
            errors.append(f"job {name}: timeout-minutes must be an integer in 1..30 (got {timeout!r})")
        steps = job.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"job {name}: missing steps")
            continue
        perms = _perms(job, data)
        write_job = _has_write(perms)
        for step in steps:
            if not isinstance(step, dict):
                errors.append(f"job {name}: step is not a mapping")
                continue
            run = str(step.get("run", ""))
            uses = str(step.get("uses", ""))
            if "secrets." in run or "secrets." in uses:
                errors.append(f"job {name}: step references secrets")
            if write_job:
                for forbidden in FORBIDDEN_COMMANDS_IN_WRITE_JOBS:
                    if forbidden in run:
                        errors.append(f"job {name} has write permission and runs research code ({forbidden})")
                if uses.startswith("actions/checkout"):
                    ref = str(_mapping(step.get("with")).get("ref", ""))
                    if "head_sha" in ref or "pull_request" in ref or "github.event" in ref:
                        errors.append(f"job {name} has write permission and checks out untrusted ref {ref!r}")
    return errors


def validate_specific(name: str, path: Path) -> list[str]:
    errors: list[str] = []
    text, data, problem = _read_and_parse(path)
    if text is None:
        return [problem or "cannot read workflow"]
    if data is None:
        return [problem or "invalid workflow"]
    on_block = _on(data)
    triggers = _triggers(on_block)
    raw_jobs = data.get("jobs")
    jobs = raw_jobs if isinstance(raw_jobs, dict) else {}
    if not isinstance(raw_jobs, dict):
        errors.append("jobs must be a mapping")
    top_perms = data.get("permissions", {})
    if not isinstance(top_perms, dict):
        errors.append("top-level permissions must be a mapping")
        top_perms = {}

    if name == "research-cycle.yml":
        schedule = (on_block or {}).get("schedule") if isinstance(on_block, dict) else None
        crons = [s.get("cron", "") for s in (schedule or []) if isinstance(s, dict)]
        if not crons or not all(re.match(r"^\d+ \* \* \* \*$", c) for c in crons):
            errors.append("research-cycle must run on an hourly cron schedule")
        if "workflow_dispatch" not in triggers:
            errors.append("research-cycle missing workflow_dispatch")
        if data.get("concurrency") is None:
            errors.append("research-cycle missing concurrency group (max one active run)")
        research = jobs.get("research")
        publish = jobs.get("publish")
        if not isinstance(research, dict) or not isinstance(publish, dict):
            errors.append("research-cycle needs research and publish jobs")
        else:
            if _has_write(_perms(research, data)):
                errors.append("research job must not have write permissions")
            if str((_perms(research, data)).get("contents")) != "read":
                errors.append("research job must declare contents: read")
            env = _mapping(research.get("env"))
            if str(env.get("OMEGA_MODEL_MODE", "")) != "deterministic":
                errors.append("research job env OMEGA_MODEL_MODE must be deterministic")
            research_steps = research.get("steps") if isinstance(research.get("steps"), list) else []
            checkout_steps = [s for s in research_steps if isinstance(s, dict) and str(s.get("uses", "")).startswith("actions/checkout")]
            if not checkout_steps or any(_mapping(s.get("with")).get("persist-credentials") is not False for s in checkout_steps):
                errors.append("research job checkout must set persist-credentials: false")
            p_perms = _perms(publish, data)
            if p_perms.get("contents") != "write" or p_perms.get("pull-requests") != "write":
                errors.append("publish job needs contents: write and pull-requests: write")
            if publish.get("needs") != "research":
                errors.append("publish job must need the research job")
            publish_steps = publish.get("steps") if isinstance(publish.get("steps"), list) else []
            p_runs = " ".join(str(s.get("run", "")) for s in publish_steps if isinstance(s, dict))
            if "publish_cycle.py" not in p_runs or "open_research_pr.py" not in p_runs:
                errors.append("publish job must run publish_cycle.py and open_research_pr.py")
    elif name == "verification.yml":
        if not {"push", "pull_request", "workflow_dispatch"} <= triggers:
            errors.append("verification must trigger on push, pull_request and workflow_dispatch")
        if _has_write(top_perms):
            errors.append("verification must be read-only")
        if "verify_all.py" not in text:
            errors.append("verification must run verify_all.py")
    elif name == "tests.yml":
        if not {"push", "pull_request", "workflow_dispatch"} <= triggers:
            errors.append("tests must trigger on push, pull_request and workflow_dispatch")
        if _has_write(top_perms):
            errors.append("tests must be read-only")
        if "pytest" not in text:
            errors.append("tests must run pytest")
    elif name == "formal-proofs.yml":
        if _has_write(top_perms):
            errors.append("formal-proofs must be read-only")
        if "verify_lean.py" not in text:
            errors.append("formal-proofs must run verify_lean.py")
        if "workflow_dispatch" not in triggers:
            errors.append("formal-proofs missing workflow_dispatch")
    elif name == "simulation.yml":
        if _has_write(top_perms):
            errors.append("simulation must be read-only")
        if "run_simulation.py" not in text:
            errors.append("simulation must run run_simulation.py")
        if "workflow_dispatch" not in triggers:
            errors.append("simulation missing workflow_dispatch")
    elif name == "auto-merge.yml":
        wr = (on_block or {}).get("workflow_run") if isinstance(on_block, dict) else None
        wr_workflows = (wr.get("workflows") or []) if isinstance(wr, dict) else []
        if not isinstance(wr, dict) or "research-cycle" not in wr_workflows:
            errors.append("auto-merge must trigger on workflow_run of research-cycle")
        if "verification" not in wr_workflows:
            errors.append("auto-merge must trigger on workflow_run of verification for labelled PRs")
        find_job = jobs.get("find-pr")
        verify_job = jobs.get("verify-pr")
        merge_job = jobs.get("merge")
        if not all(isinstance(job, dict) for job in (find_job, verify_job, merge_job)):
            errors.append("auto-merge needs find-pr, verify-pr and merge jobs")
        else:
            if _has_write(_perms(verify_job, data)):
                errors.append("auto-merge verify-pr job must be read-only")
            verify_steps = verify_job.get("steps") if isinstance(verify_job.get("steps"), list) else []
            if any(
                isinstance(s, dict)
                and str(s.get("uses", "")).startswith("actions/checkout")
                and "head_sha" not in str(_mapping(s.get("with")).get("ref", ""))
                for s in verify_steps
            ):
                errors.append("auto-merge verify-pr must check out the PR head SHA")
            merge_perms = _perms(merge_job, data)
            if merge_perms.get("contents") != "write" or merge_perms.get("pull-requests") != "write":
                errors.append("auto-merge merge job needs contents: write and pull-requests: write")
            merge_steps = merge_job.get("steps") if isinstance(merge_job.get("steps"), list) else []
            for step in merge_steps:
                if not isinstance(step, dict):
                    continue
                if str(step.get("uses", "")).startswith("actions/checkout"):
                    ref = str(_mapping(step.get("with")).get("ref", ""))
                    if "head_sha" in ref or "github.event" in ref:
                        errors.append("auto-merge merge job must not check out PR code")
            if "merge_research_pr.py" not in text:
                errors.append("auto-merge merge job must run merge_research_pr.py")
            if "--mode" not in text:
                errors.append("auto-merge merge job must pass the validated merge mode")
    elif name == "recovery.yml":
        perms = top_perms if isinstance(top_perms, dict) else {}
        if perms.get("actions") != "write" or perms.get("contents") != "read":
            errors.append("recovery needs actions: write and contents: read")
        if "schedule" not in triggers:
            errors.append("recovery needs a schedule")
        if "recover.py" not in text:
            errors.append("recovery must run recover.py")
    elif name == "dashboard.yml":
        perms = top_perms if isinstance(top_perms, dict) else {}
        if perms.get("pages") != "write" or perms.get("id-token") != "write":
            errors.append("dashboard needs pages: write and id-token: write")
        if not {"workflow_run", "workflow_dispatch", "schedule"} <= triggers:
            errors.append("dashboard must trigger on workflow_run, workflow_dispatch and schedule")
        if "deploy-pages" not in text:
            errors.append("dashboard must deploy with actions/deploy-pages")
    return errors


def validate_all(root: str | Path = ROOT) -> dict:
    root = Path(root).resolve()
    wf_dir = root / ".github" / "workflows"
    errors: list[str] = []
    files = []
    if wf_dir.is_symlink() or (wf_dir.exists() and not wf_dir.is_dir()):
        return {"passed": False, "files": files, "errors": ["workflow directory is unsafe"]}
    for name in REQUIRED_WORKFLOWS:
        path = wf_dir / name
        if path.is_symlink():
            errors.append(f"{name}: symlink workflow file is not allowed")
            continue
        if not path.exists():
            errors.append(f"{name}: missing")
            continue
        if not path.is_file():
            errors.append(f"{name}: not a regular file")
            continue
        files.append(name)
        for err in validate_workflow(path):
            errors.append(f"{name}: {err}")
        for err in validate_specific(name, path):
            errors.append(f"{name}: {err}")
    # flag unknown workflows with write permissions or pull_request_target
    if wf_dir.exists() and wf_dir.is_dir():
        for path in sorted(wf_dir.glob("*.yml")):
            if path.name in REQUIRED_WORKFLOWS:
                continue
            if path.is_symlink() or not path.is_file():
                errors.append(f"{path.name}: unsafe workflow file")
                continue
            for err in validate_workflow(path):
                errors.append(f"{path.name}: {err}")
    return {"passed": len(errors) == 0, "files": files, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    try:
        result = validate_all(args.root)
    except Exception as exc:  # noqa: BLE001
        result = {"passed": False, "files": [], "errors": [f"{type(exc).__name__}: {exc}"]}
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
