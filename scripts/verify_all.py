"""Run the full verification sweep: tests, experiment re-checks, workflows, Lean.

Writes reports/verification-report.md and reports/verification-report.json.
Exit code 0 only if every executed check passes.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.critic import CriticAgent
from experiments.registry import EXPERIMENTS
from mathematics.property_tests import run_property_checks
from mathematics.status import Check, Claim, utc_now
from orchestrator.state import load_json, save_json_atomic, save_text_atomic
from scripts.artifact_policy import paths_from_git_status, validate_changed_files
from scripts.check_workflows import validate_all as validate_workflows
from verification.engine import VerificationEngine, verify_reproducibility
from verification.lean import verify_lean_proofs


def run_pytest(root: Path, timeout: float = 600) -> dict:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout must be a positive number")
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            check=False,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"passed": False, "returncode": None, "tail": [], "stderr_tail": [f"pytest timed out after {timeout}s"], "timed_out": True}
    except OSError as exc:
        return {"passed": False, "returncode": None, "tail": [], "stderr_tail": [f"cannot run pytest: {exc}"]}
    tail = (proc.stdout or "").strip().splitlines()[-12:]
    return {"passed": proc.returncode == 0, "returncode": proc.returncode, "tail": tail, "stderr_tail": (proc.stderr or "").strip().splitlines()[-5:]}


def reverify_experiments(root: Path, config: dict | None = None) -> dict:
    """Re-run every experiment and compare status AND reproducibility hash to memory.

    The fresh claims go through the same VerificationEngine + Critic audit path
    as in a research cycle, so their reproducibility hash covers statement,
    assumptions, scope, status and evidence. A stored claim whose statement or
    evidence was rewritten (even with a recomputed self-hash) fails the fresh
    hash comparison.
    """
    stored_path = root / "memory" / "verified_results.json"
    results: list[dict] = []
    errors: list[str] = []
    try:
        stored_doc = load_json(stored_path, {"claims": []})
    except (OSError, ValueError) as exc:
        stored_doc = {"claims": []}
        errors.append(f"cannot read stored verified_results.json: {exc}")
    if not isinstance(stored_doc, dict):
        errors.append("stored verified_results.json must be a mapping")
        stored_doc = {"claims": []}
    raw_stored = stored_doc.get("claims", [])
    if not isinstance(raw_stored, list):
        errors.append("stored verified_results.json claims must be a list")
        raw_stored = []
    stored = {}
    for old_claim in raw_stored:
        if not isinstance(old_claim, dict) or not isinstance(old_claim.get("id"), str) or not old_claim.get("id"):
            errors.append(f"stored claim entry is malformed: {old_claim!r}")
            continue
        stored[old_claim["id"]] = old_claim
    critic = CriticAgent(None, config or {})
    results = []
    errors = list(errors)
    for name, fn in EXPERIMENTS.items():
        task = {"id": f"VERIFY-{name}", "title": name, "objective": "read-only verification sweep"}
        try:
            out = fn(task, {"cycle": 0, "root": str(root)})
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{name}: experiment failed: {type(exc).__name__}: {exc}")
            continue
        if not isinstance(out, dict) or not isinstance(out.get("claims"), list):
            errors.append(f"{name}: experiment result must be a mapping with a claims list")
            continue
        engine = VerificationEngine(0)
        for index, item in enumerate(out["claims"]):
            if not isinstance(item, dict) or "claim" not in item or "checks" not in item:
                errors.append(f"{name}: claim entry {index} is malformed")
                continue
            claim_obj = item["claim"]
            checks_raw = item["checks"]
            if not isinstance(claim_obj, Claim) or not isinstance(checks_raw, list):
                errors.append(f"{name}: claim entry {index} has malformed claim or checks")
                continue
            try:
                checks = [Check.from_dict(e) if isinstance(e, dict) else e for e in checks_raw]
                if not all(isinstance(c, Check) for c in checks):
                    raise ValueError("checks must contain Check objects or dicts")
                fresh = engine.evaluate(claim_obj, checks)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}: claim entry {index} could not be evaluated: {type(exc).__name__}: {exc}")
                continue
            issues = critic._audit(fresh)
            audit_check = Check(
                name="critic_agent_audit",
                kind="critic",
                passed=not issues,
                essential=True,
                detail=(
                    "Critic audit passed: status, evidence kinds, assumptions and scope are consistent."
                    if not issues
                    else "Critic audit found issues: " + "; ".join(issues)
                ),
                data={"issues": issues, "status_before": fresh.status},
            )
            audit_checks: list[Check] = [Check.from_dict(e) for e in fresh.evidence] + [audit_check]
            fresh = engine.evaluate(fresh, audit_checks)  # type: ignore[arg-type]
            old = stored.get(fresh.id)
            old_status = old.get("status") if old else None
            stored_hash = old.get("reproducibility_hash") if old else None
            hash_match = True if old is None else stored_hash == fresh.reproducibility_hash
            if old is not None and old_status != fresh.status:
                errors.append(f"{fresh.id}: stored status {old_status} != fresh status {fresh.status}")
            if old is not None and not hash_match:
                errors.append(
                    f"{fresh.id}: stored reproducibility hash {str(stored_hash)[:16]}... does not match fresh deterministic re-run "
                    f"{fresh.reproducibility_hash[:16]}... (statement, assumptions, scope or evidence differs)"
                )
            results.append({
                "experiment": name,
                "claim_id": fresh.id,
                "fresh_status": fresh.status,
                "stored_status": old_status,
                "match": old is None or old_status == fresh.status,
                "hash_match": hash_match,
                "fresh_hash": fresh.reproducibility_hash,
                "stored_hash": stored_hash,
                "checks": len(fresh.evidence),
                "failed_checks": [e["name"] for e in fresh.evidence if not e["passed"]],
            })
    for cid, old in stored.items():
        try:
            ok = verify_reproducibility(Claim.from_dict(old))
        except Exception as exc:  # noqa: BLE001
            ok = False
            errors.append(f"{cid}: cannot parse stored claim: {exc}")
            continue
        if not ok:
            errors.append(f"{cid}: stored reproducibility hash does not match stored content")
    if stored:
        fresh_ids = {r["claim_id"] for r in results}
        for cid in stored:
            if cid not in fresh_ids:
                errors.append(f"{cid}: stored claim has no registered experiment")
    return {"results": results, "errors": errors, "stored_claim_count": len(stored)}


def check_git_allowlist(root: Path, config: dict) -> dict:
    """Reject uncommitted or PR changes outside the allowlist (used on CI checkouts)."""
    try:
        proc = subprocess.run(["git", "status", "--porcelain", "-uall"], check=False, cwd=str(root), capture_output=True, text=True, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return {"passed": True, "skipped": f"git unavailable: {exc}", "paths": []}
    if proc.returncode != 0:
        return {"passed": True, "skipped": "not a git worktree", "paths": []}
    paths = paths_from_git_status(proc.stdout)
    # The verification report itself is generated untracked inside reports/ and is allowed.
    errors = validate_changed_files(paths, config)
    return {"passed": len(errors) == 0, "errors": errors, "paths": paths}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--skip-lean", action="store_true")
    parser.add_argument("--skip-pytest", action="store_true")
    parser.add_argument("--skip-git-allowlist", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(json.dumps({"overall_passed": False, "failures": [f"root is not a directory: {root}"]}))
        return 1
    try:
        config = load_json(root / "config" / "omega.json")
    except (OSError, ValueError) as exc:
        print(json.dumps({"overall_passed": False, "failures": [f"cannot read config/omega.json: {exc}"]}))
        return 1
    if not isinstance(config, dict):
        print(json.dumps({"overall_passed": False, "failures": ["config/omega.json must be a mapping"]}))
        return 1

    reports = root / "reports"
    if reports.is_symlink():
        print(json.dumps({"overall_passed": False, "failures": ["reports directory must not be a symlink"]}))
        return 1
    if reports.exists() and not reports.is_dir():
        print(json.dumps({"overall_passed": False, "failures": ["reports path must be a directory"]}))
        return 1
    try:
        reports.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(json.dumps({"overall_passed": False, "failures": [f"cannot create reports directory: {exc}"]}))
        return 1
    json_report = reports / "verification-report.json"
    md_report = reports / "verification-report.md"
    for report_path in (json_report, md_report):
        if report_path.is_symlink():
            print(json.dumps({"overall_passed": False, "failures": [f"report path must not be a symlink: {report_path.name}"]}))
            return 1
        if report_path.exists() and report_path.is_dir():
            print(json.dumps({"overall_passed": False, "failures": [f"report path must be a file: {report_path.name}"]}))
            return 1

    pytest_res = {"passed": True, "skipped": True} if args.skip_pytest else run_pytest(root)
    prop = run_property_checks()
    exp = reverify_experiments(root, config)
    wf = validate_workflows(root)
    lean = verify_lean_proofs(root, run=not args.skip_lean)
    lean_status = "skipped" if args.skip_lean else ("passed" if lean.get("passed") else ("unavailable" if not lean.get("available") else "failed"))
    git_check = {"passed": True, "skipped": "disabled"} if args.skip_git_allowlist else check_git_allowlist(root, config)

    failures = []
    if not pytest_res.get("passed"):
        failures.append("pytest failed")
    if not prop.get("passed"):
        failures.append("property checks failed")
    if exp["errors"]:
        failures.append("experiment re-verification errors")
    if not wf.get("passed"):
        failures.append("workflow validation errors")
    if lean_status == "failed":
        failures.append("Lean check failed")
    if not git_check.get("passed"):
        failures.append("changes outside the research artefact allowlist")

    passed = len(failures) == 0
    report = {
        "date": datetime.now(UTC).date().isoformat(),
        "overall_passed": passed,
        "failures": failures,
        "pytest": pytest_res,
        "property_checks": prop,
        "experiments": exp,
        "workflows": wf,
        "lean": {"status": lean_status, "toolchain_tested": lean.get("toolchain_tested"), "files": [{k: f.get(k) for k in ("path", "passed", "detail")} for f in lean.get("files", [])]},
        "git_allowlist": git_check,
        "generated_at": utc_now(),
    }
    try:
        save_json_atomic(json_report, report)
    except OSError as exc:
        print(json.dumps({"overall_passed": False, "failures": [f"cannot write verification report: {exc}"]}))
        return 1

    rows = "\n".join(
        f"| {r['experiment']} | {r['claim_id']} | {r['stored_status'] or '-'} | {r['fresh_status']} | {'yes' if r['match'] else 'NO'} | {'yes' if r['hash_match'] else 'NO'} | {r['checks']} |"
        for r in exp["results"]
    )
    md = f"""# Verification Report

- Date (UTC): {report['date']}
- Overall: **{'PASS' if passed else 'FAIL'}**
- Failures: {', '.join(failures) or 'none'}

## Checks

| Check | Result |
| --- | --- |
| pytest | {'skipped' if pytest_res.get('skipped') else ('pass' if pytest_res.get('passed') else 'FAIL')} |
| property-based checks | {'pass' if prop.get('passed') else 'FAIL'} |
| experiment re-verification | {'pass' if not exp['errors'] else 'FAIL'} ({len(exp['results'])} claims) |
| workflow validation | {'pass' if wf.get('passed') else 'FAIL'} ({len(wf.get('files', []))} workflows) |
| Lean 4 proofs | {lean_status} |
| artifact allowlist | {'skipped' if git_check.get('skipped') else ('pass' if git_check.get('passed') else 'FAIL')} |

## Experiment re-verification (stored memory vs fresh run)

The fresh run repeats the VerificationEngine + Critic audit path. `Hash match`
compares the stored reproducibility hash with the fresh one, so rewritten
statements or evidence fail even if the status is unchanged.

| Experiment | Claim | Stored | Fresh | Match | Hash match | Checks |
| --- | --- | --- | --- | --- | --- | --- |
{rows}

## Workflow validation errors

{chr(10).join('- ' + e for e in wf.get('errors', [])) or '- none'}

## Experiment errors

{chr(10).join('- ' + e for e in exp['errors']) or '- none'}

## Notes

- This sweep re-runs the deterministic experiments in memory and compares statuses.
- It does not execute untrusted code with write permissions and uses no secrets.
- A passed sweep is not a physical theory; see SCIENTIFIC_STANDARDS.md.
"""
    try:
        save_text_atomic(md_report, md)
    except OSError as exc:
        print(json.dumps({"overall_passed": False, "failures": [f"cannot write verification report: {exc}"]}))
        return 1
    pytest_tail = pytest_res.get("tail")
    if not isinstance(pytest_tail, list):
        pytest_tail = []
    print(json.dumps({
        "overall_passed": passed,
        "failures": failures,
        "pytest": pytest_res.get("passed"),
        "pytest_tail": pytest_tail[-3:],
        "experiments": len(exp["results"]),
        "experiment_errors": exp["errors"][:8],
        "workflows_passed": wf.get("passed"),
        "workflow_errors": wf.get("errors", [])[:8],
        "git_allowlist": git_check,
        "lean": lean_status,
        "report": str(reports / "verification-report.md"),
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
