"""Tests for research cycles, planning cycles, budget limits and failure handling."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from mathematics.status import Claim, utc_now
from orchestrator.checkpoint import build_checkpoint
from orchestrator.cycle import run_cycle
from orchestrator.state import MemoryStore, load_json, save_json_atomic
from verification.engine import verify_reproducibility

ROOT = Path(__file__).resolve().parents[1]


def test_first_cycle_completes_planck_units(fresh_repo):
    summary = run_cycle(fresh_repo, task_id="T-001")
    assert summary["status"] == "completed"
    assert summary["cycle"] == 1
    assert summary["task_id"] == "T-001"
    assert summary["claims"] == {
        "C-PLANCK-1": "FORMALLY_VERIFIED",
        "C-PLANCK-2": "FORMALLY_VERIFIED",
        "C-PLANCK-3": "NUMERICALLY_SUPPORTED",
    }
    assert summary["critic_issues"] == 0
    assert summary["infrastructure_issues"] == []

    store = MemoryStore(fresh_repo).load()
    assert store.validate() == []
    assert store.research_state["cycle"] == 1
    assert store.research_state["status"] == "active"
    assert store.research_state["next_task_id"] == "T-002"
    assert store.research_state["last_successful_verification"]
    assert store.checkpoint["cycle"] == 1
    assert store.checkpoint["status"] == "completed"
    assert store.checkpoint["next_task_id"] == "T-002"
    assert store.resource_usage["totals"]["cycles"] == 1
    assert store.resource_usage["history"][-1]["task_id"] == "T-001"
    assert store.resource_usage["history"][-1]["llm_backend"] == "deterministic"

    claims = {c["id"]: c for c in store.verified_results["claims"]}
    assert set(claims) == {"C-PLANCK-1", "C-PLANCK-2", "C-PLANCK-3"}
    for claim in claims.values():
        assert verify_reproducibility(Claim.from_dict(claim)) is True
        assert claim["cycle"] == 1

    stored = store.task_queue["tasks"]
    t1 = next(t for t in stored if t["id"] == "T-001")
    assert t1["status"] == "completed" and t1["completed_cycle"] == 1
    assert t1["claim_ids"] == ["C-PLANCK-1", "C-PLANCK-2", "C-PLANCK-3"]
    t2 = next(t for t in stored if t["id"] == "T-002")
    assert t2["status"] == "pending"
    assert t2.get("prompt_generated") is True
    assert (fresh_repo / t2["prompt_path"]).exists()

    report = fresh_repo / "reports" / "cycle-0001.md"
    assert report.exists()
    text = report.read_text(encoding="utf-8")
    assert "C-PLANCK-1" in text and "FORMALLY_VERIFIED" in text
    assert "A passed check is not a physical theory" in text
    theory_files = list((fresh_repo / "theories").glob("T-001-*.md"))
    assert len(theory_files) == 1
    next_prompt_text = (fresh_repo / "memory" / "next_prompt.md").read_text(encoding="utf-8")
    assert next_prompt_text.startswith("# OMEGA FOLLOW-UP TASK PROMPT - T-002")
    assert "Completed cycles before this task: 1" in next_prompt_text
    assert "Last cycle: completed (task T-001)" in next_prompt_text

    agents = store.agent_memory["agents"]
    assert len(agents) == 10
    assert agents["director"]["last_cycle"] == 1
    assert agents["critic"]["last_cycle"] == 1


def test_budget_limit_skips_cycle(fresh_repo):
    usage = load_json(fresh_repo / "memory" / "resource_usage.json")
    today = datetime.now(timezone.utc).date().isoformat()
    usage["daily"][today] = {"cycles": 12, "runtime_seconds": 1.0, "llm_calls": 0, "llm_tokens": 0}
    save_json_atomic(fresh_repo / "memory" / "resource_usage.json", usage)
    summary = run_cycle(fresh_repo, task_id="T-001")
    assert summary["status"] == "budget_skipped"
    assert "daily cycle limit" in summary["reason"]
    store = MemoryStore(fresh_repo).load()
    assert store.research_state["cycle"] == 0
    assert store.verified_results["claims"] == []


def test_planning_cycle_generates_prompts_then_goes_idle(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    for task in store.task_queue["tasks"]:
        if task["status"] == "pending":
            task["status"] = "completed"
    store.save()

    summary = run_cycle(fresh_repo, mode="planning")
    assert summary["status"] == "planning"
    assert summary["cycle"] == 1
    written_ids = [p["id"] for p in summary["prompts_written"]]
    # T-019 is executable now; the proposed tasks are T-020 and T-021.
    assert written_ids == ["T-020", "T-021"]
    for p in summary["prompts_written"]:
        assert (fresh_repo / p["path"]).exists()
        assert "implementation" in (fresh_repo / p["path"]).read_text(encoding="utf-8")
    assert (fresh_repo / "reports" / "cycle-0001.md").exists()
    next_prompt = (fresh_repo / "memory" / "next_prompt.md").read_text(encoding="utf-8")
    assert "T-020" in next_prompt
    store = MemoryStore(fresh_repo).load()
    assert store.research_state["cycle"] == 1
    assert store.research_state["next_task_id"] == "T-020"
    assert store.verified_results["claims"] == []

    idle = run_cycle(fresh_repo, mode="planning")
    assert idle["status"] == "idle"
    assert MemoryStore(fresh_repo).load().research_state["cycle"] == 1


def test_unknown_task_id_raises(fresh_repo):
    with pytest.raises(ValueError):
        run_cycle(fresh_repo, task_id="T-999")


def test_failed_experiment_is_archived_and_retried(fresh_repo, monkeypatch):
    import experiments.registry as registry

    def boom(task, context):
        raise RuntimeError("simulated experiment failure")

    monkeypatch.setitem(registry.EXPERIMENTS, "planck_units", boom)
    summary = run_cycle(fresh_repo, task_id="T-001")
    assert summary["status"] == "failed"
    assert "simulated experiment failure" in summary["error"]
    store = MemoryStore(fresh_repo).load()
    task = next(t for t in store.task_queue["tasks"] if t["id"] == "T-001")
    assert task["status"] == "pending"
    assert task["attempts"] == 1
    assert "simulated experiment failure" in task["last_error"]
    assert store.research_state["cycle"] == 1
    assert store.verified_results["claims"] == []
    report = (fresh_repo / "reports" / "cycle-0001.md").read_text(encoding="utf-8")
    assert "FAILED" in report and "simulated experiment failure" in report
    assert any(a["id"] == "F-ERR-T-001-1" for a in store.failed_approaches["approaches"])
    assert store.checkpoint["status"] == "failed"


def test_checkpoint_tolerates_corrupt_store_state():
    class _Store:
        research_state = {"cycle": "bad"}
        resource_usage = {
            "limits": {"max_cycles_per_day": "bad"},
            "daily": {utc_now()[:10]: "bad"},
        }

        def state_hash(self):
            return "hash"

    ckpt = build_checkpoint(_Store(), "completed", None, "bad-next-task", None, "reports/x.md")
    assert ckpt["cycle"] == 0
    assert ckpt["next_task_id"] is None and ckpt["next_task_title"] is None
    assert ckpt["budget_remaining_today"] is None

    bad_usage = _Store()
    bad_usage.resource_usage = "corrupt"
    ckpt2 = build_checkpoint(bad_usage, "planning", None, None, None, None)
    assert ckpt2["budget_remaining_today"] is None

    usage = {"limits": {"max_cycles_per_day": 5}, "daily": {utc_now()[:10]: {"cycles": "bad"}}}

    class _Store2(_Store):
        research_state = "corrupt"
        resource_usage = usage

    ckpt3 = build_checkpoint(_Store2(), "planning", None, {"id": "T-1", "title": "t"}, None, None)
    assert ckpt3["cycle"] == 0
    assert ckpt3["next_task_id"] == "T-1"
    assert ckpt3["budget_remaining_today"] == 5


def test_run_cycle_reports_corrupt_config_and_memory_shapes(fresh_repo):
    (fresh_repo / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        run_cycle(fresh_repo, task_id="T-001")
    (fresh_repo / "config" / "omega.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        run_cycle(fresh_repo, task_id="T-001")
    save_json_atomic(fresh_repo / "config" / "omega.json", {"budget": {"max_cycles_per_day": "bad"}})
    usage_path = fresh_repo / "memory" / "resource_usage.json"
    save_json_atomic(usage_path, {"daily": "corrupt", "totals": "corrupt", "history": "corrupt"})
    summary = run_cycle(fresh_repo, task_id="T-001")
    assert summary["status"] == "completed"
    saved_usage = load_json(usage_path)
    assert saved_usage["totals"]["cycles"] == 1
    assert isinstance(saved_usage["history"], list) and len(saved_usage["history"]) == 1


def test_run_cycle_rejects_non_object_memory_file(fresh_repo):
    save_json_atomic(fresh_repo / "memory" / "task_queue.json", ["not", "an", "object"])
    with pytest.raises(ValueError, match="task_queue"):
        run_cycle(fresh_repo, task_id="T-001")


def test_run_cycle_cli_reports_malformed_and_non_utf8_config(tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "omega.json").write_text("{not json", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_cycle.py"), "--root", str(tmp_path), "--task-id", "T-001"],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["status"] == "error" and "config/omega.json" in payload["error"]

    (config_dir / "omega.json").write_bytes(b"\xff\xfe")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_cycle.py"), "--root", str(tmp_path), "--llm-mode", "deterministic"],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["status"] == "error" and "config/omega.json" in payload["error"]

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_cycle.py"), "--root", str(tmp_path / "missing")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    assert "root is not a directory" in json.loads(proc.stdout)["error"]


def test_run_simulation_cli_rejects_negative_seed_and_symlink_output(tmp_path):
    from scripts.run_simulation import run_simulation

    with pytest.raises(ValueError, match="non-negative"):
        run_simulation("lqc_bounce", -1)

    target = tmp_path / "target.json"
    target.write_text("keep", encoding="utf-8")
    link = tmp_path / "out.json"
    link.symlink_to(target)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_simulation.py"), "--experiment", "lqc_bounce", "--seed", "1", "--out", str(link)],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    assert "symlink" in json.loads(proc.stdout)["error"]
    assert target.read_text(encoding="utf-8") == "keep"

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_simulation.py"), "--experiment", "lqc_bounce", "--seed", "-1", "--out", str(tmp_path / "out.json")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    assert "non-negative" in json.loads(proc.stdout)["error"]


def test_init_memory_rejects_malformed_configs_and_symlink_paths(tmp_path):
    from scripts.init_memory import initialize_memory

    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "config" / "research_program.json").write_text("{not json", encoding="utf-8")
    (root / "config" / "omega.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="research_program.json"):
        initialize_memory(root)
    (root / "config" / "research_program.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        initialize_memory(root)
    (root / "config" / "research_program.json").write_text(json.dumps({"tasks": [1, 2]}), encoding="utf-8")
    with pytest.raises(ValueError, match="objects"):
        initialize_memory(root)
    (root / "config" / "research_program.json").write_text(json.dumps({"tasks": []}), encoding="utf-8")
    (root / "config" / "omega.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="omega.json"):
        initialize_memory(root)
    (root / "config" / "omega.json").write_text("{}", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "hypotheses").symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        initialize_memory(root)
    assert not (outside / "registry.json").exists()


def test_memory_store_rejects_symlink_non_utf8_and_non_finite_json(fresh_repo, tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"cycle": 5}), encoding="utf-8")
    state_path = fresh_repo / "memory" / "research_state.json"
    state_path.unlink()
    state_path.symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        MemoryStore(fresh_repo).load()
    with pytest.raises(ValueError, match="symlink"):
        run_cycle(fresh_repo, task_id="T-001")
    state_path.unlink()
    state_path.write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError, match="cannot read memory/research_state.json"):
        run_cycle(fresh_repo, task_id="T-001")
    state_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read memory/research_state.json"):
        run_cycle(fresh_repo, task_id="T-001")
    bad_json = tmp_path / "nan.json"
    bad_json.write_text('{"x": NaN}', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON constant"):
        load_json(bad_json)
    link_json = tmp_path / "link.json"
    link_json.symlink_to(bad_json)
    with pytest.raises(ValueError, match="symlink"):
        load_json(link_json)


def test_memory_save_rejects_symlink_target_without_clobbering(fresh_repo, tmp_path):
    store = MemoryStore(fresh_repo).load()
    target = tmp_path / "target.json"
    target.write_text("keep", encoding="utf-8")
    state_path = fresh_repo / "memory" / "research_state.json"
    state_path.unlink()
    state_path.symlink_to(target)
    with pytest.raises(ValueError, match="symlink"):
        store.save()
    assert target.read_text(encoding="utf-8") == "keep"


def test_budget_handles_mixed_daily_keys_and_non_finite_totals():
    from orchestrator.budget import Budget

    now = datetime(2026, 12, 21, tzinfo=timezone.utc)
    today = now.date().isoformat()
    usage = {
        "daily": {1: {"cycles": 1}, "x": {"cycles": 2}, today: {"cycles": "bad", "runtime_seconds": float("nan")}},
        "totals": {"cycles": float("inf"), "runtime_seconds": float("nan"), "llm_calls": "bad", "extra": float("inf")},
        "history": [],
    }
    budget = Budget(usage, {"max_cycles_per_day": 12, "extra": float("nan")}, now=now)
    assert budget.can_run() == (True, "ok")
    assert budget.day["cycles"] == 0 and budget.day["runtime_seconds"] == 0.0
    summary = budget.summary()
    text = json.dumps(summary, allow_nan=False)
    assert "NaN" not in text and "Infinity" not in text
    assert summary["totals"]["cycles"] == 0
    assert summary["totals"]["extra"] == "inf"
    assert usage["limits"]["extra"] == "nan"


def test_planning_cycle_rejects_traversal_prompt_path(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    for task in store.task_queue["tasks"]:
        if task["status"] == "pending":
            task["status"] = "completed"
    proposed = next(t for t in store.task_queue["tasks"] if t["status"] == "proposed")
    proposed["id"] = "../escape"
    proposed["prompt_generated"] = False
    proposed["prompt_path"] = "../escape.md"
    store.save()
    with pytest.raises(ValueError, match="unsafe prompt path"):
        run_cycle(fresh_repo, mode="planning")
    assert not (fresh_repo / "escape.md").exists()
    assert not (fresh_repo.parent / "escape.md").exists()


def test_planning_cycle_rejects_symlink_prompt_file(fresh_repo, tmp_path):
    store = MemoryStore(fresh_repo).load()
    for task in store.task_queue["tasks"]:
        if task["status"] == "pending":
            task["status"] = "completed"
    proposed = next(t for t in store.task_queue["tasks"] if t["status"] == "proposed")
    proposed["id"] = "T-900"
    proposed["title"] = "Safe"
    proposed["prompt_generated"] = False
    proposed["prompt_path"] = ""
    store.save()
    outside = tmp_path / "outside"
    outside.mkdir()
    generated = fresh_repo / "prompts" / "generated"
    generated.mkdir(parents=True, exist_ok=True)
    (generated / "T-900-safe.md").symlink_to(outside / "pwn.md")
    with pytest.raises(ValueError, match="unsafe prompt path"):
        run_cycle(fresh_repo, mode="planning")
    assert not (outside / "pwn.md").exists()


def _test_tar(path, files, meta):
    import io
    import tarfile

    with tarfile.open(path, "w:gz") as tf:
        data = json.dumps(meta).encode("utf-8")
        info = tarfile.TarInfo("artifact_meta.json")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tf.addfile(info, io.BytesIO(content))
    return path


def test_publish_rejects_symlink_state_meta_and_prevalidates_destinations(fresh_repo, tmp_path):
    from scripts.publish_cycle import publish

    meta = {"cycle": 1, "status": "completed", "task_id": "T-001", "title": "x", "claims": {}}
    archive = _test_tar(tmp_path / "ok.tar.gz", {"reports/ok.md": b"ok"}, meta)
    outside = tmp_path / "outside"
    outside.mkdir()
    (fresh_repo / "reports" / "link.md").symlink_to(outside / "target.md")
    two = _test_tar(tmp_path / "two.tar.gz", {"reports/ok.md": b"new", "reports/link.md": b"x"}, meta)
    ok_path = fresh_repo / "reports" / "ok.md"
    ok_path.write_text("old", encoding="utf-8")
    with pytest.raises(ValueError, match="symlink"):
        publish(two, fresh_repo)
    assert ok_path.read_text(encoding="utf-8") == "old"
    assert not (outside / "target.md").exists()

    state_path = fresh_repo / "memory" / "research_state.json"
    original_state = state_path.read_text(encoding="utf-8")
    state_path.unlink()
    outside_state = tmp_path / "outside_state.json"
    outside_state.write_text(json.dumps({"cycle": 0}), encoding="utf-8")
    state_path.symlink_to(outside_state)
    with pytest.raises(ValueError, match="symlink"):
        publish(archive, fresh_repo)
    state_path.unlink()
    state_path.write_text(original_state, encoding="utf-8")

    config_path = fresh_repo / "config" / "omega.json"
    original_config = config_path.read_text(encoding="utf-8")
    config_path.write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        publish(archive, fresh_repo)
    config_path.write_text(original_config, encoding="utf-8")

    meta_path = fresh_repo / "memory" / ".last_publish_meta.json"
    meta_path.symlink_to(outside / "publish_meta.json")
    with pytest.raises(ValueError, match="symlink"):
        publish(archive, fresh_repo)
    assert not (outside / "publish_meta.json").exists()


def test_dashboard_rejects_non_utf8_template_and_writes_atomically(fresh_repo):
    from scripts.build_dashboard import build_dashboard

    dashboard = fresh_repo / "dashboard"
    template = dashboard / "template.html"
    original = template.read_text(encoding="utf-8")
    template.write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError, match="cannot read dashboard template"):
        build_dashboard(fresh_repo)
    template.write_text(original, encoding="utf-8")
    summary = build_dashboard(fresh_repo)
    data_text = (dashboard / "data.json").read_text(encoding="utf-8")
    json.loads(data_text, parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)))
    assert summary["index"].endswith("index.html")
    assert not list(dashboard.glob("*.tmp"))
