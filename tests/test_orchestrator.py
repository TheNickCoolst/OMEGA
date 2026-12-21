"""Tests for research cycles, planning cycles, budget limits and failure handling."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from mathematics.status import Claim, utc_now
from orchestrator.checkpoint import build_checkpoint
from orchestrator.cycle import run_cycle
from orchestrator.state import MemoryStore, load_json, save_json_atomic
from verification.engine import verify_reproducibility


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
    # T-018 is executable now; the only proposed task is T-019.
    assert written_ids == ["T-019"]
    for p in summary["prompts_written"]:
        assert (fresh_repo / p["path"]).exists()
        assert "implementation" in (fresh_repo / p["path"]).read_text(encoding="utf-8")
    assert (fresh_repo / "reports" / "cycle-0001.md").exists()
    next_prompt = (fresh_repo / "memory" / "next_prompt.md").read_text(encoding="utf-8")
    assert "T-019" in next_prompt
    store = MemoryStore(fresh_repo).load()
    assert store.research_state["cycle"] == 1
    assert store.research_state["next_task_id"] == "T-019"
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
