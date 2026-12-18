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
