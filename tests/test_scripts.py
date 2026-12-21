"""Tests for trusted publishing scripts, dashboard build and recovery logic."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tarfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import make_repo

from experiments.common import make_claim
from mathematics.status import Check
from orchestrator.state import MemoryStore, load_json, save_json_atomic
from scripts import recover, verify_all
from scripts.artifact_policy import (
    allowed_artifact_file,
    existing_allowed_paths,
    normalize_rel,
    paths_from_git_status,
    validate_artifact_member,
    validate_changed_files,
)
from scripts.build_dashboard import build_dashboard
from scripts.find_research_pr import (
    AUTOMERGE_LABEL,
    find_pr,
    validate_automerge_pr,
    validate_pr,
)
from scripts.merge_research_pr import merge_pr
from scripts.open_research_pr import commit_message_for, open_pr, pr_body_for
from scripts.package_artifacts import package_artifacts
from scripts.publish_cycle import publish
from scripts.recover import decide_action

ROOT = Path(__file__).resolve().parents[1]
CONFIG = load_json(ROOT / "config" / "omega.json")


def _set_state(root: Path, cycle: int, status: str = "completed", task_id: str | None = "T-001", claims: dict | None = None):
    store = MemoryStore(root).load()
    store.research_state["cycle"] = cycle
    store.research_state["last_cycle"] = {
        "cycle": cycle,
        "status": status,
        "task_id": task_id,
        "title": "Test cycle",
        "claims": claims or {"C-TEST-1": "FORMALLY_VERIFIED"},
    }
    store.save()
    return store


# ---------- artifact policy ----------

def test_artifact_allowlist_accepts_generated_data_only():
    for rel in ("memory/research_state.json", "reports/cycle-0001.md", "prompts/generated/T-007-x.md",
                "hypotheses/registry.json", "theories/T-001-x.md", "failures/F-001-x.md",
                "dashboard/index.html", "dashboard/data.json"):
        assert allowed_artifact_file(rel, CONFIG) is True, rel
    for rel in ("config/omega.json", "dashboard/template.html", "experiments/registry.py", "scripts/publish_cycle.py",
                "README.md", "../evil.json", "/etc/passwd", "memory/../config/omega.json", "memory\\x.json",
                "memory/script.py", "memory/x.exe", "dashboard/index.html.bak", "README.md"):
        assert allowed_artifact_file(rel, CONFIG) is False, rel


def test_validate_artifact_member_rejects_unsafe_or_large():
    assert validate_artifact_member("reports/cycle-0001.md", 100, CONFIG) == "reports/cycle-0001.md"
    with pytest.raises(ValueError):
        validate_artifact_member("../evil.md", 10, CONFIG)
    with pytest.raises(ValueError):
        validate_artifact_member("/abs.md", 10, CONFIG)
    with pytest.raises(ValueError):
        validate_artifact_member("config/omega.json", 10, CONFIG)
    with pytest.raises(ValueError):
        validate_artifact_member("reports/big.md", 3_000_000, CONFIG)


def test_normalize_and_git_status_parsing():
    assert normalize_rel("reports/cycle-0001.md") == "reports/cycle-0001.md"
    for bad in ("./reports/x.md", "a/../b", "", "reports/", "reports//x.md", "/abs.md"):
        with pytest.raises(ValueError):
            normalize_rel(bad)
    parsed = paths_from_git_status("?? reports/cycle-0001.md\n M memory/research_state.json\nR  old.md -> new.md\n")
    assert parsed == ["reports/cycle-0001.md", "memory/research_state.json", "new.md"]
    errors = validate_changed_files(["memory/a.json", "config/omega.json"], CONFIG)
    assert len(errors) == 1 and "config/omega.json" in errors[0]


# ---------- package / publish ----------

def test_package_and_publish_roundtrip(fresh_repo, tmp_path):
    _set_state(fresh_repo, cycle=1)
    artifact = tmp_path / "artifact.tar.gz"
    summary = package_artifacts(fresh_repo, artifact, run_id="123")
    assert summary["cycle"] == 1 and summary["status"] == "completed"
    with tarfile.open(artifact, "r:gz") as tf:
        names = tf.getnames()
    assert "artifact_meta.json" in names
    assert "memory/research_state.json" in names
    assert "hypotheses/registry.json" in names
    assert all(n == "artifact_meta.json" or allowed_artifact_file(n, CONFIG) for n in names)

    target = make_repo(tmp_path / "target")
    applied = publish(artifact, target)
    assert applied["publish"] == "applied"
    assert applied["cycle"] == 1
    assert applied["task_id"] == "T-001"
    assert MemoryStore(target).load().research_state["cycle"] == 1
    assert (target / "memory" / ".last_publish_meta.json").exists()
    assert (target / "hypotheses" / "registry.json").exists()

    stale = publish(artifact, target)
    assert stale["publish"] == "skipped"
    assert "stale" in stale["reason"]


def _make_tar(path: Path, files: dict[str, bytes], meta: dict | None = None, symlink: str | None = None) -> Path:
    with tarfile.open(path, "w:gz") as tf:
        if meta is not None:
            data = json.dumps(meta).encode("utf-8")
            info = tarfile.TarInfo("artifact_meta.json")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tf.addfile(info, io.BytesIO(content))
        if symlink:
            info = tarfile.TarInfo(symlink)
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tf.addfile(info)
    return path


def test_publish_rejects_disallowed_member(fresh_repo, tmp_path):
    meta = {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    bad = _make_tar(tmp_path / "bad.tar.gz", {"config/omega.json": b"{}"}, meta)
    with pytest.raises(ValueError, match="not allowed"):
        publish(bad, fresh_repo)


def test_publish_rejects_traversal_and_symlinks(fresh_repo, tmp_path):
    meta = {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    traversal = _make_tar(tmp_path / "trav.tar.gz", {"../evil.md": b"x"}, meta)
    with pytest.raises(ValueError):
        publish(traversal, fresh_repo)
    link = _make_tar(tmp_path / "link.tar.gz", {"reports/ok.md": b"x"}, meta, symlink="reports/link.md")
    with pytest.raises(ValueError, match="regular file"):
        publish(link, fresh_repo)
    assert not (fresh_repo.parent / "evil.md").exists()


def test_publish_rejects_cycle_gap_and_bad_meta(fresh_repo, tmp_path):
    meta = {"cycle": 5, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    gap = _make_tar(tmp_path / "gap.tar.gz", {"reports/cycle-0005.md": b"x"}, meta)
    with pytest.raises(ValueError, match="cycle gap"):
        publish(gap, fresh_repo)
    no_meta = _make_tar(tmp_path / "nometa.tar.gz", {"reports/x.md": b"x"})
    with pytest.raises(ValueError, match="artifact_meta.json missing"):
        publish(no_meta, fresh_repo)


def test_publish_skips_idle_artifacts(fresh_repo, tmp_path):
    meta = {"cycle": 1, "status": "idle", "task_id": None, "title": None, "claims": {}}
    idle = _make_tar(tmp_path / "idle.tar.gz", {"reports/x.md": b"x"}, meta)
    result = publish(idle, fresh_repo)
    assert result["publish"] == "skipped"
    assert not (fresh_repo / "reports" / "x.md").exists()


# ---------- PR helpers ----------

def test_commit_message_and_pr_body():
    assert commit_message_for(2, "T-002", "Dimensionless", "completed").startswith("research(cycle-0002): T-002")
    assert commit_message_for(8, None, None, "planning") == "checkpoint(agent): cycle-0008 planning and successor prompts"
    assert commit_message_for(1, "T-001", "x", "failed") == "research(cycle-0001): record failed experiment T-001"
    body = pr_body_for({"next_task_id": "T-002", "last_cycle": {"report": "reports/cycle-0001.md"}},
                       {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "t", "claims": {"C-X": "FORMALLY_VERIFIED"}},
                       "987")
    assert "Run-ID: 987" in body
    assert "C-X" in body and "FORMALLY_VERIFIED" in body
    assert "allowlisted" in body


def test_open_pr_dry_run_lists_only_allowlisted_changes(fresh_repo):
    import subprocess

    _set_state(fresh_repo, cycle=1)
    subprocess.run(["git", "init", "-q"], cwd=fresh_repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=fresh_repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=fresh_repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=fresh_repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=fresh_repo, check=True)
    (fresh_repo / "reports" / "cycle-0001.md").write_text("# r", encoding="utf-8")
    save_json_atomic(fresh_repo / "memory" / ".last_publish_meta.json",
                     {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "Test", "claims": {"C-X": "FORMALLY_VERIFIED"}})
    result = open_pr(fresh_repo, run_id="55", dry_run=True)
    assert result["pr"] == "dry_run"
    assert result["branch"] == "research/cycle-0001"
    assert "reports/cycle-0001.md" in result["files"]
    assert all(not f.startswith("memory/.last_publish_meta") for f in result["files"])


def _pr_fixture(**overrides) -> dict:
    pr = {
        "number": 7,
        "headRefName": "research/cycle-0001",
        "headRefOid": "a" * 40,
        "baseRefName": "main",
        "state": "OPEN",
        "isCrossRepository": False,
        "body": "Run-ID: 42",
        "files": [{"path": "memory/research_state.json"}, {"path": "reports/cycle-0001.md"}],
        "url": "https://github.com/TheNickCoolst/OMEGA/pull/7",
    }
    pr.update(overrides)
    return pr


def test_validate_pr_accepts_clean_research_pr():
    res = validate_pr(_pr_fixture(), CONFIG, "42")
    assert res["eligible"] is True, res["errors"]
    assert res["head_sha"] == "a" * 40
    assert res["pr_number"] == 7


@pytest.mark.parametrize("overrides,needle", [
    ({"files": [{"path": "memory/a.json"}, {"path": "config/omega.json"}]}, "outside allowlist"),
    ({"files": [{"path": "../x.json"}]}, "unsafe"),
    ({"files": []}, "no changed files"),
    ({"isCrossRepository": True}, "fork"),
    ({"baseRefName": "dev"}, "base"),
    ({"headRefName": "feature/cycle-0001"}, "head branch"),
    ({"state": "CLOSED"}, "state"),
    ({"body": "no marker"}, "Run-ID"),
])
def test_validate_pr_rejects_unsafe_or_mismatched_prs(overrides, needle):
    res = validate_pr(_pr_fixture(**overrides), CONFIG, "42")
    assert res["eligible"] is False
    assert any(needle in e for e in res["errors"]), res["errors"]


def _automerge_pr_fixture(**overrides) -> dict:
    pr = {
        "number": 9,
        "headRefName": "agent/auto-pr",
        "headRefOid": "c" * 40,
        "baseRefName": "main",
        "state": "OPEN",
        "isCrossRepository": False,
        "labels": [{"name": AUTOMERGE_LABEL}],
        "files": [{"path": ".github/workflows/auto-merge.yml"}, {"path": "scripts/find_research_pr.py"}],
        "url": "https://github.com/TheNickCoolst/OMEGA/pull/9",
    }
    pr.update(overrides)
    return pr


def test_validate_automerge_pr_accepts_labelled_same_repo_pr_with_verified_sha():
    res = validate_automerge_pr(_automerge_pr_fixture(), CONFIG, "c" * 40)
    assert res["eligible"] is True, res["errors"]
    assert res["mode"] == "automerge"
    assert res["head_sha"] == "c" * 40
    as_string = validate_automerge_pr(_automerge_pr_fixture(labels=[AUTOMERGE_LABEL]), CONFIG, "c" * 40)
    assert as_string["eligible"] is True, as_string["errors"]
    missing_sha = validate_automerge_pr(_automerge_pr_fixture(), CONFIG, "")
    assert missing_sha["eligible"] is False
    assert any("missing verified head SHA" in e for e in missing_sha["errors"]), missing_sha["errors"]


@pytest.mark.parametrize("overrides,head_sha,needle", [
    ({"labels": []}, "c" * 40, "automerge"),
    ({"isCrossRepository": True}, "c" * 40, "fork"),
    ({"baseRefName": "dev"}, "c" * 40, "base"),
    ({"headRefName": "main"}, "c" * 40, "head branch"),
    ({"files": []}, "c" * 40, "no changed files"),
    ({"state": "CLOSED"}, "c" * 40, "state"),
    ({}, "d" * 40, "verified SHA"),
])
def test_validate_automerge_pr_rejects_ineligible_prs(overrides, head_sha, needle):
    res = validate_automerge_pr(_automerge_pr_fixture(**overrides), CONFIG, head_sha)
    assert res["eligible"] is False
    assert any(needle in e for e in res["errors"]), res["errors"]


def test_find_pr_routes_verification_pull_request_to_automerge_mode(tmp_path):
    fixture = tmp_path / "pr.json"
    fixture.write_text(json.dumps(_automerge_pr_fixture()), encoding="utf-8")
    res = find_pr(ROOT, run_id="77", pr_json=str(fixture), trigger_workflow="verification", event="pull_request", head_sha="c" * 40)
    assert res["eligible"] is True, res["errors"]
    assert res["mode"] == "automerge"
    skipped = find_pr(ROOT, run_id="77", pr_json=str(fixture), trigger_workflow="verification", event="push", head_sha="c" * 40)
    assert skipped["eligible"] is False
    assert skipped["mode"] == "automerge"


# ---------- recovery decision ----------

def _recover_inputs(now: datetime):
    runs = []
    prs = []
    usage = {"daily": {}}
    return runs, prs, usage


def test_recovery_dispatches_when_stalled():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    runs, prs, usage = _recover_inputs(now)
    decision = decide_action(runs, prs, usage, CONFIG, now=now)
    assert decision["dispatch"] is True


def test_recovery_skips_when_run_active():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    runs = [{"status": "in_progress", "conclusion": None, "createdAt": now.isoformat(), "updatedAt": now.isoformat()}]
    assert decide_action(runs, [], {"daily": {}}, CONFIG, now=now)["dispatch"] is False


def test_recovery_skips_when_research_pr_open():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    prs = [{"number": 3, "headRefName": "research/cycle-0001"}]
    d = decide_action([], prs, {"daily": {}}, CONFIG, now=now)
    assert d["dispatch"] is False and "PR" in d["reason"]
    other = [{"number": 4, "headRefName": "feature/manual"}]
    assert decide_action([], other, {"daily": {}}, CONFIG, now=now)["dispatch"] is True


def test_recovery_skips_after_recent_success():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    runs = [{"status": "completed", "conclusion": "success", "createdAt": (now - timedelta(minutes=50)).isoformat(), "updatedAt": (now - timedelta(minutes=30)).isoformat()}]
    d = decide_action(runs, [], {"daily": {}}, CONFIG, now=now)
    assert d["dispatch"] is False and "recent successful" in d["reason"]


def test_recovery_skips_on_daily_budget_or_recent_failed_run():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    old_success = {"status": "completed", "conclusion": "success", "createdAt": (now - timedelta(hours=5)).isoformat(), "updatedAt": (now - timedelta(hours=4)).isoformat()}
    today = now.date().isoformat()
    d = decide_action([old_success], [], {"daily": {today: {"cycles": 12}}}, CONFIG, now=now)
    assert d["dispatch"] is False and "budget" in d["reason"]
    failed_recent = {"status": "completed", "conclusion": "failure", "createdAt": (now - timedelta(minutes=10)).isoformat(), "updatedAt": (now - timedelta(minutes=5)).isoformat()}
    d = decide_action([old_success, failed_recent], [], {"daily": {}}, CONFIG, now=now)
    assert d["dispatch"] is False and "last hour" in d["reason"]


# ---------- merge validation ----------

class _GhResult:
    def __init__(self, stdout: str, returncode: int = 0, stderr: str = ""):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def test_merge_refuses_sha_mismatch_and_never_calls_merge(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        return _GhResult(json.dumps(_pr_fixture()))

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 7, "b" * 40, "42")
    assert result["merged"] is False
    assert any("head SHA changed" in e for e in result["errors"])
    assert not any("merge" in a for a in calls)


def test_merge_dry_run_accepts_allowlisted_pr(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        return _GhResult(json.dumps(_pr_fixture()))

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 7, "a" * 40, "42", dry_run=True)
    assert result["dry_run"] is True
    assert result["merged"] is False
    assert result["mode"] == "research"
    assert not any("merge" in a for a in calls)


def test_merge_automerge_mode_accepts_labelled_code_pr(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        return _GhResult(json.dumps(_automerge_pr_fixture()))

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 9, "c" * 40, "77", dry_run=True, mode="automerge")
    assert result["dry_run"] is True
    assert result["mode"] == "automerge"
    assert not any("merge" in a for a in calls)


def test_merge_automerge_mode_rejects_unlabelled_pr(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        return _GhResult(json.dumps(_automerge_pr_fixture(labels=[])))

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 9, "c" * 40, "77", mode="automerge")
    assert result["merged"] is False
    assert any("automerge" in e for e in result["errors"])
    assert not any(a[:2] == ["pr", "merge"] for a in calls)


def test_merge_automerge_mode_rejects_empty_expected_sha(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        return _GhResult(json.dumps(_automerge_pr_fixture()))

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 9, "", "77", mode="automerge")
    assert result["merged"] is False
    assert any("head SHA changed" in e for e in result["errors"])
    assert not any(a[:2] == ["pr", "merge"] for a in calls)


def test_merge_dispatches_followups_after_merge(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    calls = []

    def fake_gh(args, timeout=120):
        calls.append(args)
        if args[:2] == ["pr", "view"]:
            return _GhResult(json.dumps(_pr_fixture()))
        return _GhResult("ok")

    monkeypatch.setattr(mr, "_gh", fake_gh)
    result = merge_pr(fresh_repo, 7, "a" * 40, "42")
    assert result["merged"] is True
    assert any(a[:2] == ["pr", "merge"] and "--squash" in a for a in calls)
    assert result["dispatched"]["verification.yml"] == "dispatched"
    assert result["dispatched"]["dashboard.yml"] == "dispatched"


# ---------- dashboard ----------

def test_dashboard_build_escapes_untrusted_data(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    store.verified_results["claims"] = [{
        "id": "C-XSS-1", "title": '<script>alert("x")</script>', "statement": "</script><img src=x onerror=alert(1)>",
        "status": "FORMALLY_VERIFIED", "assumptions": ["a"], "scope": "test", "evidence": [], "task_id": "T-001",
        "hypothesis_id": "H-001", "cycle": 1, "updated_at": "2026-12-18T00:00:00+00:00",
        "reproducibility_hash": "abc", "notes": "n",
    }]
    store.research_state["cycle"] = 1
    store.save()
    (fresh_repo / "reports" / "cycle-0001.md").write_text("# Research Cycle 0001 - XSS test\n\n- Date (UTC): 2026-12-18T00:00:00+00:00\n\nBody <b>text</b>\n", encoding="utf-8")
    (fresh_repo / "theories" / "T-001-test.md").write_text("# T-001 - Theory\n\nInsight\n", encoding="utf-8")
    summary = build_dashboard(fresh_repo)
    html = (fresh_repo / "dashboard" / "index.html").read_text(encoding="utf-8")
    data = json.loads((fresh_repo / "dashboard" / "data.json").read_text(encoding="utf-8"))
    assert summary["claims"] == 1 and summary["reports"] == 1
    assert "/*__OMEGA_DATA__*/null" not in html
    assert '<script>alert("x")</script>' not in html
    assert "</script><img src=x" not in html
    assert "\\u003cscript\\u003ealert" in html
    assert "C-XSS-1" in html
    assert "Research Cycle 0001 - XSS test" in html
    assert data["claims"][0]["title"] == '<script>alert("x")</script>'
    assert data["stats"]["verified_count"] == 1
    assert data["reports"][0]["cycle"] == 1
    assert data["theories"][0]["title"] == "T-001 - Theory"
    html_lower = html.lower()
    assert "<script src" not in html_lower and "http://" not in html_lower.replace("http://www.w3.org", "")  # no external scripts


def test_dashboard_requires_placeholder(fresh_repo):
    (fresh_repo / "dashboard" / "template.html").write_text("<html></html>", encoding="utf-8")
    with pytest.raises(ValueError):
        build_dashboard(fresh_repo)


# ---------- JSON, registry and recovery error paths ----------

def test_recover_checkpoint_validation_and_github_json_parsing(tmp_path):
    ckpt = tmp_path / "checkpoint.json"
    assert "missing" in recover.checkpoint_problem(ckpt)
    ckpt.write_text("{not json", encoding="utf-8")
    assert "unreadable" in recover.checkpoint_problem(ckpt)
    ckpt.write_text("{}", encoding="utf-8")
    assert "incomplete" in recover.checkpoint_problem(ckpt)
    valid = {
        "schema_version": 1,
        "cycle": 2,
        "status": "completed",
        "next_step": "go",
        "next_task_id": None,
        "last_report": None,
        "pending_changes": [],
        "updated_at": "2026-12-18T00:00:00+00:00",
    }
    ckpt.write_text(json.dumps(valid), encoding="utf-8")
    assert recover.checkpoint_problem(ckpt) is None
    ckpt.write_text(json.dumps(dict(valid, cycle=True)), encoding="utf-8")
    assert "integer" in recover.checkpoint_problem(ckpt)
    with pytest.raises(ValueError):
        recover.parse_github_list("{}")
    with pytest.raises(ValueError):
        recover.parse_github_list("{not json")
    assert recover.parse_github_list('[{"a":1}, "x"]') == [{"a": 1}]


def test_decide_action_tolerates_naive_timestamps_and_malformed_inputs():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    runs = [{
        "status": "completed",
        "conclusion": "success",
        "createdAt": "2026-12-18T11:00:00",
        "updatedAt": "2026-12-18T11:00:00",
    }]
    decision = recover.decide_action(
        runs,
        [],
        {"daily": {now.date().isoformat(): {"cycles": "bad"}}},
        {"budget": {"max_cycles_per_day": "bad"}},
        now=now,
    )
    assert decision["dispatch"] is False and "recent successful" in decision["reason"]
    malformed = recover.decide_action("bad", "bad", "bad", "bad", now=now)
    assert malformed["dispatch"] is True


def test_recover_cli_rejects_incomplete_checkpoint(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "omega.json").write_text("{}", encoding="utf-8")
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "checkpoint.json").write_text("{}", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "recover.py"), "--root", str(tmp_path), "--dry-run"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["dispatch"] is False and "checkpoint incomplete" in payload["reason"]


def test_recover_cli_reports_invalid_json_inputs(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "recover.py"), "--root", str(tmp_path), "--dry-run"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["dispatch"] is False and "cannot read recovery inputs" in payload["reason"]


def _fake_verification_experiment(task, ctx):
    claim = make_claim("C-JSON-1", "t", "s", ["a"], "unit test", "T-TEST")
    checks = [
        Check("n1", "numeric", True, "ok"),
        Check("n2", "numeric", True, "ok"),
        Check("critic_numeric_parameters", "critic", True, "ok"),
    ]
    return {"claims": [{"claim": claim, "checks": checks}]}


def test_reverify_experiments_reports_corrupt_stored_json(fresh_repo, monkeypatch):
    monkeypatch.setattr(verify_all, "EXPERIMENTS", {"fake": _fake_verification_experiment})
    stored = fresh_repo / "memory" / "verified_results.json"
    stored.write_text("{not json", encoding="utf-8")
    out = verify_all.reverify_experiments(fresh_repo, CONFIG)
    assert any("cannot read stored verified_results.json" in e for e in out["errors"])
    assert out["results"][0]["claim_id"] == "C-JSON-1"

    stored.write_text(json.dumps({"claims": "bad"}), encoding="utf-8")
    out = verify_all.reverify_experiments(fresh_repo, CONFIG)
    assert any("claims must be a list" in e for e in out["errors"])

    stored.write_text(json.dumps({"claims": ["bad", {"status": "X"}]}), encoding="utf-8")
    out = verify_all.reverify_experiments(fresh_repo, CONFIG)
    assert sum("stored claim entry is malformed" in e for e in out["errors"]) == 2
    assert out["results"][0]["claim_id"] == "C-JSON-1"


def test_dashboard_tolerates_corrupt_and_empty_cycle_data(fresh_repo):
    for rel in ("memory/research_state.json", "memory/verified_results.json", "memory/resource_usage.json",
                "memory/hypotheses.json"):
        (fresh_repo / rel).write_text("{not json", encoding="utf-8")
    (fresh_repo / "hypotheses" / "registry.json").write_text("[]", encoding="utf-8")
    save_json_atomic(fresh_repo / "memory" / "task_queue.json", {"tasks": "corrupt"})
    summary = build_dashboard(fresh_repo)
    data = json.loads((fresh_repo / "dashboard" / "data.json").read_text(encoding="utf-8"))
    assert summary["claims"] == 0 and summary["reports"] == 0
    assert data["stats"]["cycles_completed"] == 0
    assert data["claims"] == [] and data["tasks"] == []
    assert data["resource_usage"]["history"] == []


def test_dashboard_strict_json_with_malformed_and_non_finite_entries(fresh_repo):
    save_json_atomic(fresh_repo / "memory" / "verified_results.json", {
        "claims": ["bad", {"id": "C-BAD-1", "status": ["unhashable"], "data": float("nan")}],
    })
    (fresh_repo / "memory" / "research_state.json").write_text(
        json.dumps({"cycle": "bad", "open_questions": []}), encoding="utf-8"
    )
    save_json_atomic(fresh_repo / "memory" / "task_queue.json", {
        "tasks": [
            "bad",
            {"id": "T-X", "status": "pending", "priority": "bad"},
            {"id": "T-Y", "status": "completed", "completed_cycle": "bad"},
        ],
    })
    save_json_atomic(fresh_repo / "memory" / "resource_usage.json", {
        "daily": {"2026-12-21": "bad", "2026-12-20": {"cycles": 2}},
        "history": ["bad", {"llm_calls": "bad", "llm_tokens": 5}],
        "totals": "bad",
    })
    build_dashboard(fresh_repo)
    data_text = (fresh_repo / "dashboard" / "data.json").read_text(encoding="utf-8")

    def reject(token):
        raise ValueError(token)

    data = json.loads(data_text, parse_constant=reject)
    assert data["stats"]["cycles_completed"] == 0
    assert [t["id"] for t in data["upcoming_tasks"]] == ["T-X"]
    assert [t["id"] for t in data["completed_tasks"]] == ["T-Y"]
    assert data["resource_usage"]["daily"] == [{"date": "2026-12-20", "cycles": 2}]
    assert data["claims"][0]["id"] == "C-BAD-1"
    assert data["claims"][0]["data"] == "nan"
    html = (fresh_repo / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "NaN" not in html and "Infinity" not in html


def test_publish_rejects_malformed_meta_and_config(fresh_repo, tmp_path):
    meta = {"cycle": "bad", "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    bad_cycle = _make_tar(tmp_path / "badcycle.tar.gz", {"reports/cycle-0001.md": b"x"}, meta)
    with pytest.raises(ValueError, match="invalid cycle"):
        publish(bad_cycle, fresh_repo)
    not_object = tmp_path / "notobject.tar.gz"
    with tarfile.open(not_object, "w:gz") as tf:
        data = b"[1, 2, 3]"
        info = tarfile.TarInfo("artifact_meta.json")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    with pytest.raises(ValueError, match="JSON object"):
        publish(not_object, fresh_repo)
    broken_meta = tmp_path / "brokenmeta.tar.gz"
    with tarfile.open(broken_meta, "w:gz") as tf:
        data = b"{not json"
        info = tarfile.TarInfo("artifact_meta.json")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    with pytest.raises(ValueError, match="not valid JSON"):
        publish(broken_meta, fresh_repo)
    (fresh_repo / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    ok = _make_tar(tmp_path / "ok.tar.gz", {"reports/cycle-0001.md": b"x"}, {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}})
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        publish(ok, fresh_repo)
    (fresh_repo / "config" / "omega.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        publish(ok, fresh_repo)
    save_json_atomic(fresh_repo / "config" / "omega.json", {"budget": {"artifact_max_bytes": 0}})
    with pytest.raises(ValueError, match="artifact_max_bytes"):
        publish(ok, fresh_repo)


def test_artifact_policy_rejects_symlink_escape_and_malformed_config(fresh_repo, tmp_path):
    from scripts.artifact_policy import (
        existing_allowed_paths,
        normalize_rel,
        validate_artifact_member,
        validate_changed_files,
    )

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.md").write_text("secret", encoding="utf-8")
    (fresh_repo / "reports" / "leak.md").symlink_to(outside / "secret.md")
    (fresh_repo / "reports" / "linkdir").symlink_to(outside)
    paths = existing_allowed_paths(fresh_repo, CONFIG)
    rels = {str(p.relative_to(fresh_repo)) for p in paths}
    assert "reports/leak.md" not in rels
    assert not any(rel.startswith("reports/linkdir/") for rel in rels)

    assert allowed_artifact_file("memory/a.json", {"allowed_artifact_prefixes": "memory/", "allowed_artifact_suffixes": None}) is False
    assert allowed_artifact_file("memory/a.json", "not-a-dict") is False
    assert allowed_artifact_file("memory/a.json", {"allowed_artifact_prefixes": ["memory"], "allowed_artifact_suffixes": [".json"]}) is True
    assert allowed_artifact_file("memoryevil/a.json", {"allowed_artifact_prefixes": ["memory"], "allowed_artifact_suffixes": [".json"]}) is False
    with pytest.raises(ValueError):
        normalize_rel("reports/a\x00.md")
    with pytest.raises(ValueError):
        validate_artifact_member("reports/a.md", True, CONFIG)
    with pytest.raises(ValueError):
        validate_artifact_member("reports/a.md", "10", CONFIG)
    assert validate_changed_files("not-a-list", CONFIG)
    assert validate_changed_files([None, 5], CONFIG)


def test_package_artifacts_handles_corrupt_state_and_non_finite_meta(fresh_repo, tmp_path):
    save_json_atomic(fresh_repo / "memory" / "research_state.json", {
        "cycle": "bad",
        "last_cycle": {"status": "completed", "task_id": "T-001", "title": "t", "claims": {"C-X": float("nan")}},
    })
    artifact = tmp_path / "artifact.tar.gz"
    summary = package_artifacts(fresh_repo, artifact, run_id="123")
    assert summary["cycle"] == 0 and summary["status"] == "completed"
    with tarfile.open(artifact, "r:gz") as tf:
        meta = json.loads(tf.extractfile("artifact_meta.json").read().decode("utf-8"), parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)))
    assert meta["cycle"] == 0
    assert meta["claims"] == {"C-X": "nan"}

    (fresh_repo / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        package_artifacts(fresh_repo, artifact)
    (fresh_repo / "config" / "omega.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        package_artifacts(fresh_repo, artifact)
    save_json_atomic(fresh_repo / "config" / "omega.json", {"budget": {"artifact_max_bytes": 0}})
    with pytest.raises(ValueError, match="artifact_max_bytes"):
        package_artifacts(fresh_repo, artifact)
    save_json_atomic(fresh_repo / "config" / "omega.json", {"budget": {"artifact_max_bytes": 1000}})
    save_json_atomic(fresh_repo / "memory" / "research_state.json", ["bad"])
    with pytest.raises(ValueError, match="research_state.json"):
        package_artifacts(fresh_repo, artifact)


def test_find_pr_rejects_non_finite_json_constants(tmp_path, monkeypatch):
    import scripts.find_research_pr as frp

    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "config" / "omega.json").write_text(json.dumps(CONFIG), encoding="utf-8")

    fixture = tmp_path / "nan.json"
    fixture.write_text("[NaN]", encoding="utf-8")
    res = find_pr(root, run_id="42", pr_json=str(fixture))
    assert res["eligible"] is False
    assert "cannot read PR fixture" in res["errors"][0]



def test_find_pr_tolerates_malformed_payloads_and_gh_failures(tmp_path, monkeypatch):
    import scripts.find_research_pr as frp

    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    bad_cfg = find_pr(root, run_id="42")
    assert bad_cfg["eligible"] is False and "cannot read config/omega.json" in bad_cfg["errors"][0]
    (root / "config" / "omega.json").write_text(json.dumps(CONFIG), encoding="utf-8")

    fixture = tmp_path / "weird.json"
    fixture.write_text(json.dumps({
        "number": "bad",
        "headRefName": 5,
        "headRefOid": "a" * 40,
        "baseRefName": [],
        "state": None,
        "body": ["Run-ID: 42"],
        "labels": "automerge",
        "files": [123, {"path": 5}],
    }), encoding="utf-8")
    weird = find_pr(root, run_id="42", pr_json=str(fixture))
    assert weird["eligible"] is False and "research branch" in " ".join(weird["errors"])
    weird_auto = find_pr(root, run_id="42", pr_json=str(fixture), trigger_workflow="verification", event="pull_request", head_sha="a" * 40)
    assert weird_auto["eligible"] is False and "automerge" in " ".join(weird_auto["errors"])
    assert validate_pr("not-a-dict", {}, "42")["eligible"] is False
    assert validate_automerge_pr("not-a-dict", {}, "a" * 40)["eligible"] is False

    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    broken = find_pr(root, run_id="42", pr_json=str(tmp_path / "broken.json"))
    assert broken["eligible"] is False and "cannot read PR fixture" in broken["errors"][0]
    empty = tmp_path / "empty.json"
    empty.write_text("[]", encoding="utf-8")
    no_fixture = find_pr(root, run_id="42", pr_json=str(empty), trigger_workflow="verification", event="pull_request", head_sha="a" * 40)
    assert no_fixture["eligible"] is False and "no PR fixture supplied" in no_fixture["errors"][0]

    valid_fixture = tmp_path / "prs.json"
    pr = _pr_fixture(number="bad")
    valid_fixture.write_text(json.dumps([pr, _pr_fixture()]), encoding="utf-8")
    chosen = find_pr(root, run_id="42", pr_json=str(valid_fixture))
    assert chosen["eligible"] is True and chosen["pr_number"] == 7

    def fake_timeout(cmd, **kwargs):
        assert kwargs.get("timeout") == 120
        raise subprocess.TimeoutExpired(cmd, timeout=120)

    monkeypatch.setattr(frp.subprocess, "run", fake_timeout)
    code, _out, err = frp._gh(["pr", "list"])
    assert code == 1 and "timed out" in err

    monkeypatch.setattr(frp, "_gh", lambda args: (0, "{not json", ""))
    bad_gh = find_pr(root, run_id="42")
    assert bad_gh["eligible"] is False and "invalid JSON" in bad_gh["errors"][0]
    no_list = find_pr(root, run_id="42", trigger_workflow="verification", event="pull_request", head_sha="a" * 40)
    assert no_list["eligible"] is False and "invalid JSON" in no_list["errors"][0]


def test_run_simulation_rejects_invalid_inputs():
    from scripts.run_simulation import run_simulation

    with pytest.raises(ValueError, match="unknown simulation experiment"):
        run_simulation("does_not_exist", 1)
    with pytest.raises(ValueError, match="seed must be an integer"):
        run_simulation("lqc_bounce", "bad")
    with pytest.raises(ValueError, match="seed must be an integer"):
        run_simulation("lqc_bounce", True)


def test_run_simulation_cli_rejects_unsafe_output_directories(tmp_path, monkeypatch, capsys):
    import scripts.run_simulation as run_sim

    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "link"
    link.symlink_to(outside)
    monkeypatch.setattr(sys, "argv", ["run_simulation.py", "--experiment", "lqc_bounce", "--seed", "1", "--out", str(link / "out.json")])
    assert run_sim.main() == 1
    assert "symlink" in json.loads(capsys.readouterr().out)["error"]
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["run_simulation.py", "--experiment", "lqc_bounce", "--seed", "1", "--out", str(blocker / "out.json")])
    assert run_sim.main() == 1
    assert "not a directory" in json.loads(capsys.readouterr().out)["error"]
    assert not (outside / "out.json").exists()


def test_run_simulation_cli_reports_exception_without_overwriting_output(tmp_path, monkeypatch, capsys):
    import scripts.run_simulation as run_sim

    out = tmp_path / "result.json"
    out.write_text("keep", encoding="utf-8")

    def boom():
        raise RuntimeError("numeric failure")

    monkeypatch.setattr(run_sim.spectral_dimension, "run_default_suite", boom)
    monkeypatch.setattr(sys, "argv", ["run_simulation.py", "--experiment", "spectral_dimension", "--seed", "7", "--out", str(out)])
    assert run_sim.main() == 1
    payload = json.loads(capsys.readouterr().out)
    assert "numeric failure" in payload["error"]
    assert out.read_text(encoding="utf-8") == "keep"


def test_run_simulation_cli_sanitizes_non_finite_results(tmp_path, monkeypatch, capsys):
    import scripts.run_simulation as run_sim

    monkeypatch.setattr(run_sim.spectral_dimension, "run_default_suite", lambda: {
        "lattices": {"L": {"d_s": float("nan")}},
        "er_control": {"window_spread": float("inf")},
    })
    monkeypatch.setattr(run_sim.lqc_numeric, "solve_bounce", lambda: {"max_relative_error_vs_analytic": float("nan")})
    out = tmp_path / "result.json"
    monkeypatch.setattr(sys, "argv", ["run_simulation.py", "--experiment", "all", "--seed", "20261218", "--out", str(out)])
    assert run_sim.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["lattice_d_s"] == {} and "er_window_spread" not in payload
    assert payload["lqc_max_relative_error"] == "nan"
    assert "NaN" not in json.dumps(payload) and "Infinity" not in json.dumps(payload)

    def reject(token):
        raise ValueError(token)

    saved = json.loads(out.read_text(encoding="utf-8"), parse_constant=reject)
    assert saved["spectral_dimension"]["lattices"]["L"]["d_s"] == "nan"
    assert saved["spectral_dimension"]["er_control"]["window_spread"] == "inf"
    assert saved["lqc_bounce"]["max_relative_error_vs_analytic"] == "nan"


def test_verify_all_cli_reports_invalid_config_json(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "verify_all.py"),
            "--root",
            str(tmp_path),
            "--skip-pytest",
            "--skip-lean",
            "--skip-git-allowlist",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["overall_passed"] is False
    assert "cannot read config/omega.json" in payload["failures"][0]


def test_publish_rejects_duplicate_members_float_cycle_non_finite_meta_and_broken_archive(fresh_repo, tmp_path):
    meta = {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    duplicate = tmp_path / "dup.tar.gz"
    with tarfile.open(duplicate, "w:gz") as tf:
        data = json.dumps(meta).encode("utf-8")
        info = tarfile.TarInfo("artifact_meta.json")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
        for _ in range(2):
            info = tarfile.TarInfo("reports/cycle-0001.md")
            info.size = 1
            tf.addfile(info, io.BytesIO(b"x"))
    with pytest.raises(ValueError, match="duplicate"):
        publish(duplicate, fresh_repo)
    float_cycle = _make_tar(tmp_path / "float.tar.gz", {"reports/cycle-0001.md": b"x"}, dict(meta, cycle=1.5))
    with pytest.raises(ValueError, match="invalid cycle"):
        publish(float_cycle, fresh_repo)
    nan_meta = dict(meta, claims={"C-X": float("nan")})
    nan_archive = _make_tar(tmp_path / "nan.tar.gz", {"reports/cycle-0001.md": b"x"}, nan_meta)
    with pytest.raises(ValueError, match="not valid JSON"):
        publish(nan_archive, fresh_repo)
    with pytest.raises(ValueError, match="cannot read artifact"):
        publish(tmp_path / "missing.tar.gz", fresh_repo)
    broken = tmp_path / "broken.tar.gz"
    broken.write_bytes(b"not a tar archive")
    with pytest.raises(ValueError, match="cannot read artifact"):
        publish(broken, fresh_repo)


def test_publish_rejects_symlink_destination(fresh_repo, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (fresh_repo / "reports" / "cycle-0001.md").symlink_to(outside / "target.md")
    meta = {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    archive = _make_tar(tmp_path / "symlink_dest.tar.gz", {"reports/cycle-0001.md": b"x"}, meta)
    with pytest.raises(ValueError, match="symlink"):
        publish(archive, fresh_repo)
    assert not (outside / "target.md").exists()


def test_publish_github_output_sanitizes_newlines(fresh_repo, tmp_path, monkeypatch):
    out_file = tmp_path / "gh_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    meta = {"cycle": 1, "status": "completed", "task_id": "T-001\npwned=1", "title": "line1\nline2", "claims": {}}
    archive = _make_tar(tmp_path / "meta.tar.gz", {"reports/cycle-0001.md": b"x"}, meta)
    result = publish(archive, fresh_repo)
    assert result["publish"] == "applied"
    lines = out_file.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "publish=applied"
    assert not any(line == "pwned=1" for line in lines)
    assert any(line == "task_id=T-001 pwned=1" for line in lines)
    assert any(line == "title=line1 line2" for line in lines)


def test_open_pr_rejects_malformed_inputs(fresh_repo):
    cfg_path = fresh_repo / "config" / "omega.json"
    cfg_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        open_pr(fresh_repo, "1", dry_run=True)
    cfg_path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        open_pr(fresh_repo, "1", dry_run=True)
    save_json_atomic(cfg_path, CONFIG)
    (fresh_repo / "memory" / "research_state.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="research_state.json"):
        open_pr(fresh_repo, "1", dry_run=True)
    save_json_atomic(fresh_repo / "memory" / "research_state.json", {})
    _set_state(fresh_repo, cycle=1)
    meta_path = fresh_repo / "memory" / ".last_publish_meta.json"
    meta_path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError, match="last_publish_meta.json"):
        open_pr(fresh_repo, "1", dry_run=True)
    meta_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read memory/.last_publish_meta.json"):
        open_pr(fresh_repo, "1", dry_run=True)


@pytest.mark.parametrize("meta,needle", [
    ({"cycle": "bad"}, "invalid cycle"),
    ({"cycle": 1, "status": {"x": 1}}, "invalid status"),
    ({"cycle": 1, "status": "completed", "task_id": ["x"]}, "invalid task_id"),
    ({"cycle": 1, "status": "completed", "claims": ["x"]}, "invalid claims"),
])
def test_open_pr_rejects_malformed_publish_metadata(fresh_repo, meta, needle):
    _set_state(fresh_repo, cycle=1)
    save_json_atomic(fresh_repo / "memory" / ".last_publish_meta.json", meta)
    with pytest.raises(ValueError, match=needle):
        open_pr(fresh_repo, "1", dry_run=True)


def test_open_pr_rejects_unsafe_branch_prefix(fresh_repo):
    _set_state(fresh_repo, cycle=1)
    cfg_path = fresh_repo / "config" / "omega.json"
    for prefix in ("", "bad prefix", "-leading", "a..b", "bad\nname", "a//b", ".hidden"):
        cfg = json.loads(json.dumps(CONFIG))
        cfg.setdefault("github", {})["branch_prefix"] = prefix
        save_json_atomic(cfg_path, cfg)
        with pytest.raises(ValueError, match="branch_prefix|branch name"):
            open_pr(fresh_repo, "1", dry_run=True)


def test_pr_body_tolerates_malformed_inputs():
    body = pr_body_for("bad", {"cycle": "bad", "claims": ["x"], "status": "completed"}, None)
    assert "research cycle 0000" in body
    assert "| - | - |" in body


def test_open_pr_reports_subprocess_timeout_and_missing_git(fresh_repo, monkeypatch):
    import scripts.open_research_pr as orp

    def fake_timeout(cmd, **kwargs):
        assert kwargs.get("timeout") == 120
        raise subprocess.TimeoutExpired(cmd, timeout=120)

    monkeypatch.setattr(orp.subprocess, "run", fake_timeout)
    with pytest.raises(RuntimeError, match="timed out"):
        open_pr(fresh_repo, "1", dry_run=True)

    def fake_oserror(cmd, **kwargs):
        raise OSError("git not found")

    monkeypatch.setattr(orp.subprocess, "run", fake_oserror)
    with pytest.raises(RuntimeError, match="cannot run git"):
        open_pr(fresh_repo, "1", dry_run=True)


def test_open_pr_rejects_malformed_gh_pr_list_payload(fresh_repo, monkeypatch):
    import scripts.open_research_pr as orp

    _set_state(fresh_repo, cycle=1)
    (fresh_repo / "reports" / "cycle-0001.md").write_text("# r", encoding="utf-8")

    class _Result:
        def __init__(self, stdout: str = "", stderr: str = "", returncode: int = 0):
            self.stdout = stdout
            self.stderr = stderr
            self.returncode = returncode

    payloads = iter(["{not json", "{}", "[1, 2]"])

    def fake_run(cmd, cwd, check=True, capture=True, timeout=120):
        if cmd[:2] == ["git", "status"]:
            return _Result("?? reports/cycle-0001.md\n")
        if cmd[:2] == ["gh", "pr"]:
            return _Result(next(payloads))
        return _Result("")

    monkeypatch.setattr(orp, "_run", fake_run)
    for needle in ("invalid JSON", "non-list", "malformed PR entries"):
        with pytest.raises(RuntimeError, match=needle):
            open_pr(fresh_repo, "1")


def test_run_pytest_reports_timeout_and_missing_interpreter(tmp_path, monkeypatch):
    def fake_timeout(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, timeout=kwargs.get("timeout"))

    monkeypatch.setattr(verify_all.subprocess, "run", fake_timeout)
    res = verify_all.run_pytest(tmp_path, timeout=5)
    assert res["passed"] is False
    assert res.get("timed_out") is True
    assert "timed out" in " ".join(res["stderr_tail"])

    def fake_oserror(cmd, **kwargs):
        raise OSError("no python")

    monkeypatch.setattr(verify_all.subprocess, "run", fake_oserror)
    res = verify_all.run_pytest(tmp_path)
    assert res["passed"] is False
    assert "cannot run pytest" in " ".join(res["stderr_tail"])
    with pytest.raises(ValueError, match="timeout"):
        verify_all.run_pytest(tmp_path, timeout=0)


def test_reverify_experiments_tolerates_malformed_experiment_outputs(fresh_repo, monkeypatch):
    def raises(task, ctx):
        raise RuntimeError("boom")

    def bad_shape(task, ctx):
        return {"claims": "bad"}

    def bad_entry(task, ctx):
        claim = make_claim("C-BAD-1", "t", "s", ["a"], "unit test", "T-TEST")
        return {"claims": ["bad", {"claim": "not-a-claim", "checks": []}, {"claim": claim, "checks": ["bad-check"]}]}

    monkeypatch.setattr(verify_all, "EXPERIMENTS", {"raises": raises, "bad_shape": bad_shape, "bad_entry": bad_entry})
    out = verify_all.reverify_experiments(fresh_repo, CONFIG)
    assert any("experiment failed" in e and "boom" in e for e in out["errors"])
    assert any("mapping with a claims list" in e for e in out["errors"])
    assert sum("claim entry" in e for e in out["errors"]) >= 3
    assert out["results"] == []


def test_artifact_policy_rejects_control_chars_invalid_limits_and_escaping_prefixes(fresh_repo, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.json").write_text("{}", encoding="utf-8")
    config = json.loads(json.dumps(CONFIG))
    config["allowed_artifact_prefixes"] = list(config.get("allowed_artifact_prefixes", [])) + ["../outside"]
    paths = existing_allowed_paths(fresh_repo, config)
    assert all("secret.json" not in str(p) for p in paths)
    with pytest.raises(ValueError):
        normalize_rel("reports/a\nb.md")
    with pytest.raises(ValueError):
        validate_artifact_member("reports/a.md", 1, CONFIG, max_file_bytes=0)
    with pytest.raises(ValueError):
        validate_artifact_member("reports/a.md", 1, CONFIG, max_file_bytes="bad")


def test_package_artifacts_rejects_symlink_output_missing_root_and_float_cycle(fresh_repo, tmp_path):
    target = tmp_path / "target.tar.gz"
    target.write_text("keep", encoding="utf-8")
    link = tmp_path / "link.tar.gz"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="symlink"):
        package_artifacts(fresh_repo, link)
    assert target.read_text(encoding="utf-8") == "keep"
    with pytest.raises(ValueError, match="directory"):
        package_artifacts(tmp_path / "missing-root", tmp_path / "out.tar.gz")
    save_json_atomic(fresh_repo / "memory" / "research_state.json", {
        "cycle": 1.5,
        "last_cycle": {"status": "completed", "task_id": "T-001", "title": "t", "claims": {}},
    })
    summary = package_artifacts(fresh_repo, tmp_path / "out.tar.gz")
    assert summary["cycle"] == 0


def test_dashboard_ignores_symlinked_data_and_rejects_symlink_outputs(fresh_repo, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "state.json").write_text(json.dumps({"cycle": 99}), encoding="utf-8")
    secret = outside / "secret.md"
    secret.write_text("# Secret\nSECRET\n", encoding="utf-8")
    state_path = fresh_repo / "memory" / "research_state.json"
    state_path.unlink()
    state_path.symlink_to(outside / "state.json")
    (fresh_repo / "reports" / "cycle-0001.md").symlink_to(secret)
    (fresh_repo / "theories" / "T-001-x.md").symlink_to(secret)
    build_dashboard(fresh_repo)
    data = json.loads((fresh_repo / "dashboard" / "data.json").read_text(encoding="utf-8"))
    assert data["stats"]["cycles_completed"] == 0
    assert data["reports"] == [] and data["theories"] == []
    assert "SECRET" not in (fresh_repo / "dashboard" / "index.html").read_text(encoding="utf-8")
    target = outside / "dashboard-data.json"
    target.write_text("keep", encoding="utf-8")
    out_link = fresh_repo / "dashboard" / "data.json"
    out_link.unlink()
    out_link.symlink_to(target)
    with pytest.raises(ValueError, match="symlink"):
        build_dashboard(fresh_repo)
    assert target.read_text(encoding="utf-8") == "keep"
    outside_template = outside / "template.html"
    outside_template.write_text("<html>/*__OMEGA_DATA__*/null</html>", encoding="utf-8")
    template = fresh_repo / "dashboard" / "template.html"
    template.unlink()
    template.symlink_to(outside_template)
    with pytest.raises(ValueError, match="template"):
        build_dashboard(fresh_repo)


def test_recover_rejects_symlink_checkpoint_and_handles_gh_timeout(tmp_path, monkeypatch):
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    link = tmp_path / "checkpoint.json"
    link.symlink_to(outside)
    assert "symlink" in recover.checkpoint_problem(link)
    import scripts.recover as rec

    def fake_timeout(cmd, **kwargs):
        assert kwargs.get("timeout") == 120
        raise subprocess.TimeoutExpired(cmd, timeout=120)

    monkeypatch.setattr(rec.subprocess, "run", fake_timeout)
    code, _out, err = rec._gh(["run", "list"])
    assert code == 1 and "timed out" in err

    def fake_oserror(cmd, **kwargs):
        raise OSError("gh missing")

    monkeypatch.setattr(rec.subprocess, "run", fake_oserror)
    code, _out, err = rec._gh(["pr", "list"])
    assert code == 1 and "gh command failed" in err


def test_decide_action_normalizes_naive_now_and_malformed_config():
    now = datetime(2026, 12, 18, 12, 0)
    runs = [{
        "status": "completed",
        "conclusion": "failure",
        "createdAt": "2026-12-18T11:50:00",
        "updatedAt": "2026-12-18T11:50:00",
    }]
    d = recover.decide_action(
        runs,
        [],
        {"daily": {}},
        {"github": {"branch_prefix": 5}, "budget": {"max_cycles_per_day": True}},
        now=now,
    )
    assert d["dispatch"] is False and "last hour" in d["reason"]


def test_recover_cli_reports_invalid_workflow_name(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "omega.json").write_text(
        json.dumps({"github": {"research_workflow": "../evil.yml"}}), encoding="utf-8"
    )
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "recover.py"), "--root", str(tmp_path), "--dry-run"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["dispatch"] is False and "research_workflow" in payload["reason"]


def test_merge_pr_rejects_malformed_config_pr_number_and_gh_payloads(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    with pytest.raises(ValueError, match="pr_number"):
        merge_pr(fresh_repo, 0, "a" * 40, "42")
    (fresh_repo / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        merge_pr(fresh_repo, 7, "a" * 40, "42")
    (fresh_repo / "config" / "omega.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        merge_pr(fresh_repo, 7, "a" * 40, "42")
    save_json_atomic(fresh_repo / "config" / "omega.json", {"github": {"branch_prefix": 5}})
    with pytest.raises(ValueError, match="branch_prefix"):
        merge_pr(fresh_repo, 7, "a" * 40, "42")
    save_json_atomic(fresh_repo / "config" / "omega.json", CONFIG)
    monkeypatch.setattr(mr, "_gh", lambda args, timeout=120: _GhResult("{not json"))
    with pytest.raises(RuntimeError, match="invalid JSON"):
        merge_pr(fresh_repo, 7, "a" * 40, "42")
    monkeypatch.setattr(mr, "_gh", lambda args, timeout=120: _GhResult("[]"))
    with pytest.raises(RuntimeError, match="non-object"):
        merge_pr(fresh_repo, 7, "a" * 40, "42")


def test_merge_pr_rejects_malformed_pr_file_payloads_and_paths(fresh_repo, monkeypatch):
    import scripts.merge_research_pr as mr

    bad_files = _automerge_pr_fixture(files="not-a-list")
    monkeypatch.setattr(mr, "_gh", lambda args, timeout=120: _GhResult(json.dumps(bad_files)))
    res = merge_pr(fresh_repo, 9, "c" * 40, "77", mode="automerge")
    joined = " ".join(res["errors"])
    assert res["merged"] is False
    assert "files payload must be a list" in joined and "no changed files" in joined

    traversal = _automerge_pr_fixture(files=[{"path": "../evil.md"}, {"path": 5}])
    monkeypatch.setattr(mr, "_gh", lambda args, timeout=120: _GhResult(json.dumps(traversal)))
    res2 = merge_pr(fresh_repo, 9, "c" * 40, "77", mode="automerge")
    joined2 = " ".join(res2["errors"])
    assert res2["merged"] is False
    assert "malformed entry" in joined2 and "unsafe path" in joined2

    malformed_labels = _automerge_pr_fixture(labels="automerge", files=[{"path": "scripts/x.py"}])
    monkeypatch.setattr(mr, "_gh", lambda args, timeout=120: _GhResult(json.dumps(malformed_labels)))
    res3 = merge_pr(fresh_repo, 9, "c" * 40, "77", mode="automerge")
    assert res3["merged"] is False and "label" in " ".join(res3["errors"])


def test_merge_gh_handles_timeout_and_missing_binary(monkeypatch):
    import scripts.merge_research_pr as mr

    def fake_timeout(cmd, **kwargs):
        assert kwargs.get("timeout") == 120
        raise subprocess.TimeoutExpired(cmd, timeout=120)

    monkeypatch.setattr(mr.subprocess, "run", fake_timeout)
    proc = mr._gh(["pr", "view", "7"])
    assert proc.returncode == 1 and "timed out" in proc.stderr

    def fake_oserror(cmd, **kwargs):
        raise OSError("gh missing")

    monkeypatch.setattr(mr.subprocess, "run", fake_oserror)
    proc = mr._gh(["pr", "view", "7"])
    assert proc.returncode == 1 and "gh command failed" in proc.stderr


def test_find_pr_sanitizes_github_output_and_validates_config_fields(tmp_path, monkeypatch):
    import scripts.find_research_pr as frp

    out_file = tmp_path / "gh_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    frp._write_github_output({"eligible": "true", "errors": "a\npwned=1"})
    assert out_file.read_text(encoding="utf-8").splitlines() == ["eligible=true", "errors=a pwned=1"]

    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    cfg = json.loads(json.dumps(CONFIG))
    cfg["github"] = {"branch_prefix": 5, "main_branch": "main"}
    (root / "config" / "omega.json").write_text(json.dumps(cfg), encoding="utf-8")
    bad_prefix = find_pr(root, run_id="42")
    assert bad_prefix["eligible"] is False and "branch_prefix" in bad_prefix["errors"][0]
    cfg["github"] = {"branch_prefix": "research/cycle-", "main_branch": []}
    (root / "config" / "omega.json").write_text(json.dumps(cfg), encoding="utf-8")
    bad_main = find_pr(root, run_id="42")
    assert bad_main["eligible"] is False and "main_branch" in bad_main["errors"][0]
    (root / "config" / "omega.json").write_text(json.dumps(CONFIG), encoding="utf-8")
    monkeypatch.setattr(frp, "_gh", lambda args: (0, "{}", ""))
    non_list = find_pr(root, run_id="42")
    assert non_list["eligible"] is False and "JSON array" in non_list["errors"][0]


def test_find_pr_rejects_missing_base_state_and_bad_files():
    research = validate_pr(_pr_fixture(baseRefName=None, state=None), CONFIG, "42")
    joined = " ".join(research["errors"])
    assert research["eligible"] is False and "base" in joined and "state" in joined
    research_files = validate_pr(_pr_fixture(files=[{"path": None}, 123]), CONFIG, "42")
    assert research_files["eligible"] is False
    assert "empty path" in " ".join(research_files["errors"])
    auto = validate_automerge_pr(
        _automerge_pr_fixture(baseRefName=None, state=None, files=[{"path": "../evil.md"}, {"path": 5}]),
        CONFIG,
        "c" * 40,
    )
    joined_auto = " ".join(auto["errors"])
    assert auto["eligible"] is False
    assert "base" in joined_auto and "state" in joined_auto
    assert "malformed entries" in joined_auto and "unsafe path" in joined_auto
    bad_files = validate_automerge_pr(_automerge_pr_fixture(files="not-a-list"), CONFIG, "c" * 40)
    assert bad_files["eligible"] is False and "files payload must be a list" in " ".join(bad_files["errors"])


def test_verify_all_cli_rejects_symlink_reports(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "omega.json").write_text(
        (ROOT / "config" / "omega.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    outside = tmp_path / "outside"
    outside.mkdir()
    (tmp_path / "reports").symlink_to(outside)
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "verify_all.py"),
            "--root",
            str(tmp_path),
            "--skip-pytest",
            "--skip-lean",
            "--skip-git-allowlist",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert any("symlink" in f for f in payload["failures"])
    assert not (outside / "verification-report.json").exists()
    assert not (outside / "verification-report.md").exists()
