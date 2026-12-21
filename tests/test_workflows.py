"""Static validation and security regression tests for GitHub Actions workflows."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from scripts.check_workflows import REQUIRED_WORKFLOWS, validate_all, validate_workflow

ROOT = Path(__file__).resolve().parents[1]


def test_repository_workflows_pass_validation():
    result = validate_all(ROOT)
    assert result["passed"] is True, result["errors"]
    assert sorted(result["files"]) == sorted(REQUIRED_WORKFLOWS)
    assert len(result["files"]) == 7


def test_workflow_yaml_limits_and_safety_rules():
    wf_dir = ROOT / ".github" / "workflows"
    for name in REQUIRED_WORKFLOWS:
        text = (wf_dir / name).read_text(encoding="utf-8")
        assert "${{ secrets." not in text
        assert "pull_request_target" not in text
        assert "write-all" not in text
        data = yaml.safe_load(text)
        assert isinstance(data, dict)
        for job_name, job in data["jobs"].items():
            assert job["runs-on"] == "ubuntu-latest", f"{name}:{job_name}"
            assert isinstance(job["timeout-minutes"], int)
            assert 1 <= job["timeout-minutes"] <= 30, f"{name}:{job_name}"
            assert job["steps"], f"{name}:{job_name}"


def _copy_workflows(tmp_path: Path) -> Path:
    target = tmp_path / ".github" / "workflows"
    shutil.copytree(ROOT / ".github" / "workflows", target)
    return target


def test_missing_workflow_is_detected(tmp_path):
    wf = _copy_workflows(tmp_path)
    (wf / "recovery.yml").unlink()
    result = validate_all(tmp_path)
    assert result["passed"] is False
    assert any("recovery.yml" in e and "missing" in e for e in result["errors"])


def test_secret_reference_is_detected(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "research-cycle.yml"
    path.write_text(path.read_text(encoding="utf-8") + "\n# ${{ secrets.TOKEN }}\n", encoding="utf-8")
    errors = validate_workflow(path)
    assert any("secrets" in e for e in errors)


def test_pull_request_target_is_detected(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "verification.yml"
    path.write_text(path.read_text(encoding="utf-8") + "\n# pull_request_target\n", encoding="utf-8")
    assert any("pull_request_target" in e for e in validate_workflow(path))


def test_timeout_limit_is_enforced(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "auto-merge.yml"
    path.write_text(path.read_text(encoding="utf-8").replace("timeout-minutes: 10", "timeout-minutes: 90", 1), encoding="utf-8")
    result = validate_all(tmp_path)
    assert any("timeout-minutes" in e and "auto-merge.yml" in e for e in result["errors"])


def test_research_job_with_write_permissions_is_rejected(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "research-cycle.yml"
    text = path.read_text(encoding="utf-8")
    old = "    permissions:\n      contents: read\n    env:\n      OMEGA_MODEL_MODE: deterministic"
    new = "    permissions:\n      contents: write\n    env:\n      OMEGA_MODEL_MODE: deterministic"
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    errors = validate_all(tmp_path)["errors"]
    assert any("research job must not have write permissions" in e for e in errors)


def test_research_job_must_be_deterministic(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "research-cycle.yml"
    path.write_text(path.read_text(encoding="utf-8").replace("OMEGA_MODEL_MODE: deterministic", "OMEGA_MODEL_MODE: llama_cpp"), encoding="utf-8")
    errors = validate_all(tmp_path)["errors"]
    assert any("OMEGA_MODEL_MODE" in e for e in errors)


def test_publish_job_running_research_code_is_rejected(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "research-cycle.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("run: python scripts/open_research_pr.py --root . --run-id \"$RUN_ID\"", "run: python scripts/run_cycle.py --root ."),
        encoding="utf-8",
    )
    errors = validate_all(tmp_path)["errors"]
    assert any("runs research code" in e for e in errors)


def _workflow_data(name: str) -> dict:
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def _on_block(data: dict):
    return data.get("on", data.get(True))


def test_verification_triggers_on_labeled_pull_requests_read_only():
    data = _workflow_data("verification.yml")
    on_block = _on_block(data)
    assert "pull_request" in on_block
    types = set(on_block["pull_request"].get("types", []))
    assert {"opened", "synchronize", "reopened", "labeled", "ready_for_review"} <= types
    assert data["permissions"]["contents"] == "read"
    assert data["jobs"]["verify"]["permissions"]["contents"] == "read"


def test_auto_merge_labeled_pr_separation_of_read_and_write_jobs():
    data = _workflow_data("auto-merge.yml")
    wr = _on_block(data)["workflow_run"]
    assert {"research-cycle", "verification"} <= set(wr["workflows"])
    jobs = data["jobs"]
    assert "head_repository.full_name == github.repository" in str(jobs["find-pr"].get("if", ""))
    verify_job = jobs["verify-pr"]
    assert verify_job["permissions"]["contents"] == "read"
    verify_checkouts = [s for s in verify_job["steps"] if str(s.get("uses", "")).startswith("actions/checkout")]
    assert verify_checkouts and all("head_sha" in str((s.get("with") or {}).get("ref", "")) for s in verify_checkouts)
    merge_job = jobs["merge"]
    assert merge_job["permissions"]["contents"] == "write"
    merge_checkouts = [s for s in merge_job["steps"] if str(s.get("uses", "")).startswith("actions/checkout")]
    assert merge_checkouts and all("head_sha" not in str((s.get("with") or {}).get("ref", "")) for s in merge_checkouts)
    merge_runs = " ".join(str(s.get("run", "")) for s in merge_job["steps"])
    assert "merge_research_pr.py" in merge_runs and "--mode" in merge_runs


def test_auto_merge_requires_verification_trigger(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "auto-merge.yml"
    text = path.read_text(encoding="utf-8")
    old = 'workflows: ["research-cycle", "verification"]'
    assert old in text
    path.write_text(text.replace(old, 'workflows: ["research-cycle"]', 1), encoding="utf-8")
    errors = validate_all(tmp_path)["errors"]
    assert any("verification" in e and "auto-merge.yml" in e for e in errors), errors


def test_auto_merge_requires_mode_passthrough(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "auto-merge.yml"
    text = path.read_text(encoding="utf-8")
    old = ' --mode "$MODE"'
    assert old in text
    path.write_text(text.replace(old, "", 1), encoding="utf-8")
    errors = validate_all(tmp_path)["errors"]
    assert any("merge mode" in e and "auto-merge.yml" in e for e in errors), errors


def test_malformed_and_non_utf8_workflows_are_reported(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "research-cycle.yml"
    path.write_text("on: [\n", encoding="utf-8")
    result = validate_all(tmp_path)
    assert result["passed"] is False
    assert any("research-cycle.yml" in e and "invalid YAML" in e for e in result["errors"])
    path.write_bytes(b"\xff\xfe")
    result = validate_all(tmp_path)
    assert result["passed"] is False
    assert any("research-cycle.yml" in e and "cannot read workflow" in e for e in result["errors"])


def test_malformed_job_shapes_do_not_crash_validation(tmp_path):
    wf = _copy_workflows(tmp_path)
    path = wf / "auto-merge.yml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["jobs"]["find-pr"] = "not-a-dict"
    data["jobs"]["verify-pr"]["steps"] = ["not-a-step", {"uses": "actions/checkout", "with": "not-a-mapping"}]
    data["jobs"]["merge"]["steps"] = [{"uses": "actions/checkout", "with": "bad"}, "bad"]
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    result = validate_all(tmp_path)
    assert result["passed"] is False
    assert any("auto-merge.yml" in e for e in result["errors"])


def test_symlink_workflow_file_and_directory_are_rejected(tmp_path):
    wf = _copy_workflows(tmp_path)
    outside = tmp_path / "outside.yml"
    outside.write_text((wf / "recovery.yml").read_text(encoding="utf-8"), encoding="utf-8")
    (wf / "recovery.yml").unlink()
    (wf / "recovery.yml").symlink_to(outside)
    result = validate_all(tmp_path)
    assert result["passed"] is False
    assert any("recovery.yml" in e and "symlink" in e for e in result["errors"])

    root2 = tmp_path / "repo2"
    outside_dir = tmp_path / "outside_wf"
    outside_dir.mkdir()
    (root2 / ".github").mkdir(parents=True)
    (root2 / ".github" / "workflows").symlink_to(outside_dir)
    result = validate_all(root2)
    assert result["passed"] is False
    assert any("workflow directory" in e for e in result["errors"])
