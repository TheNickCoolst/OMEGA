"""Tests for persistent memory, budget accounting and checkpointing."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from mathematics.status import Claim
from orchestrator.budget import Budget
from orchestrator.state import MemoryStore, bounded_append, json_safe, load_json, save_json_atomic
from scripts.init_memory import initialize_memory


def test_memory_initialisation_creates_required_files(fresh_repo):
    for name in ("research_state.json", "agent_memory.json", "task_queue.json", "failed_approaches.json",
                 "verified_results.json", "checkpoint.json", "resource_usage.json", "next_prompt.md"):
        assert (fresh_repo / "memory" / name).exists(), name
    store = MemoryStore(fresh_repo).load()
    assert store.validate() == []
    assert store.research_state["cycle"] == 0
    assert len(store.task_queue["tasks"]) == 18
    assert (fresh_repo / "hypotheses" / "registry.json").exists()


def test_memory_roundtrip_and_state_hash(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    h1 = store.state_hash()
    assert h1 == MemoryStore(fresh_repo).load().state_hash()
    store.research_state["cycle"] = 3
    store.save()
    assert MemoryStore(fresh_repo).load().research_state["cycle"] == 3
    assert store.state_hash() != h1


def test_memory_load_fails_when_file_missing(fresh_repo):
    (fresh_repo / "memory" / "next_prompt.md").unlink()
    with pytest.raises(FileNotFoundError):
        MemoryStore(fresh_repo).load()


def test_init_memory_is_idempotent_unless_forced(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    store.research_state["cycle"] = 9
    store.save()
    assert initialize_memory(fresh_repo, force=False) == []
    assert MemoryStore(fresh_repo).load().research_state["cycle"] == 9
    written = initialize_memory(fresh_repo, force=True)
    assert "research_state.json" in written
    assert MemoryStore(fresh_repo).load().research_state["cycle"] == 0


def test_atomic_json_and_bounded_append(tmp_path):
    path = tmp_path / "nested" / "x.json"
    save_json_atomic(path, {"a": 1})
    assert load_json(path) == {"a": 1}
    items = []
    for i in range(120):
        bounded_append(items, i, max_len=100)
    assert len(items) == 100
    assert items[0] == 20 and items[-1] == 119


def test_budget_daily_limit_and_new_day():
    cfg = {"max_cycles_per_day": 2, "max_runtime_seconds_per_cycle": 900}
    usage = {"daily": {}, "totals": {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0}, "history": []}
    day1 = datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc)
    budget = Budget(usage, cfg, now=day1)
    assert budget.can_run()[0] is True
    budget.record(1, "T-001", "completed", 1.5, {"calls": 2, "total_tokens": 100})
    budget.record(2, "T-002", "completed", 2.5, {"calls": 1, "total_tokens": 50})
    assert budget.can_run() == (False, "daily cycle limit reached (2/2)")
    assert budget.remaining_today() == 0
    assert budget.day["llm_calls"] == 3 and budget.day["llm_tokens"] == 150
    assert usage["totals"]["cycles"] == 2
    day2 = datetime(2026, 12, 19, 0, 5, tzinfo=timezone.utc)
    b2 = Budget(usage, cfg, now=day2)
    assert b2.can_run()[0] is True
    assert b2.day["cycles"] == 0
    assert usage["totals"]["cycles"] == 2


def test_json_safe_serialization_handles_non_finite_floats(tmp_path):
    path = tmp_path / "x.json"
    save_json_atomic(path, {"nan": float("nan"), "inf": float("inf"), "ninf": float("-inf"), "nested": [1.5]})
    text = path.read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text

    def reject(token):
        raise ValueError(token)

    data = json.loads(text, parse_constant=reject)
    assert data["nan"] == "nan" and data["inf"] == "inf" and data["ninf"] == "-inf"
    assert data["nested"] == [1.5]
    assert json_safe((float("nan"),)) == ["nan"]


def test_non_finite_evidence_keeps_hash_after_json_roundtrip(tmp_path):
    claim = Claim(
        id="C-NAN-1",
        title="t",
        statement="s",
        assumptions=["a"],
        scope="unit test",
        evidence=[{"name": "n", "kind": "numeric", "passed": True, "data": {"value": float("nan")}}],
    )
    claim.finalize()
    path = tmp_path / "claim.json"
    save_json_atomic(path, claim.to_dict())
    reloaded = Claim.from_dict(load_json(path))
    assert reloaded.compute_hash() == claim.reproducibility_hash


def test_budget_history_is_bounded():
    cfg = {"max_cycles_per_day": 500}
    usage = {"daily": {}, "totals": {}, "history": []}
    budget = Budget(usage, cfg, now=datetime(2026, 12, 18, tzinfo=timezone.utc))
    for i in range(75):
        budget.record(i, None, "planning", 0.01)
    assert len(usage["history"]) == 60
    assert len(usage["daily"]) == 1


def test_budget_tolerates_corrupt_usage_and_config():
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    today = now.date().isoformat()
    usage = {
        "daily": {today: "corrupt", "2026-12-01": {"cycles": "bad"}},
        "totals": "corrupt",
        "history": "corrupt",
    }
    budget = Budget(usage, {"max_cycles_per_day": "bad", "max_runtime_seconds_per_cycle": "bad"}, now=now)
    assert budget.can_run() == (True, "ok")
    assert budget.remaining_today() == 12
    budget.record(1, None, "planning", float("nan"), {"calls": "bad", "total_tokens": float("inf"), "fallbacks": -3})
    budget.record(2, None, "planning", -5, "not-a-dict")
    assert budget.day["cycles"] == 2
    assert budget.day["runtime_seconds"] == 0.0
    assert budget.day["llm_calls"] == 0 and budget.day["llm_tokens"] == 0
    assert usage["totals"]["cycles"] == 2
    assert len(usage["history"]) == 2
    assert usage["history"][0]["llm_fallbacks"] == 0
    summary = budget.summary()
    assert summary["max_cycles_per_day"] == 12
    assert summary["cycles_today"] == 2
    # completely non-dict inputs must not crash
    b2 = Budget("bad", "bad", now=now)
    assert b2.can_run()[0] is True
    assert b2.summary()["cycles_today"] == 0


def test_budget_rejects_invalid_runtime_limit():
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    budget = Budget({}, {"max_runtime_seconds_per_cycle": 0}, now=now)
    assert budget.can_run() == (False, "invalid runtime budget")
    budget2 = Budget({}, {"max_runtime_seconds_per_cycle": "bad"}, now=now)
    assert budget2.can_run() == (True, "ok")
