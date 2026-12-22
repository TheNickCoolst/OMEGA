"""Tests for the ten-role agent system and prompt generation."""
from __future__ import annotations

import json

from agents.archivist import ArchivistAgent
from agents.base import AgentContext
from agents.critic import CriticAgent
from agents.director import DirectorAgent
from agents.discovery import DiscoveryAgent
from agents.infrastructure import InfrastructureAgent
from agents.mathematics import MathematicsAgent
from agents.optimization import OptimizationAgent
from agents.prompts import build_prompt, write_prompt
from agents.simulation import SimulationAgent
from agents.theoretical_physics import TheoreticalPhysicsAgent
from agents.verification import VerificationAgent
from models.runtime import DeterministicBackend
from orchestrator.state import MemoryStore

AGENT_CLASSES = [
    DirectorAgent, MathematicsAgent, TheoreticalPhysicsAgent, DiscoveryAgent, SimulationAgent,
    VerificationAgent, CriticAgent, OptimizationAgent, InfrastructureAgent, ArchivistAgent,
]


def test_all_ten_roles_are_registered():
    roles = {cls.role for cls in AGENT_CLASSES}
    assert roles == {
        "director", "mathematics", "theoretical_physics", "discovery", "simulation",
        "verification", "critic", "optimization", "infrastructure", "archivist",
    }
    assert len(AGENT_CLASSES) == 10


def test_agent_prompt_contains_all_mandatory_sections(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    task = next(t for t in store.task_queue["tasks"] if t["id"] == "T-002")
    prompt = build_prompt(task, store, cycle=2, kind="executable")
    required = [
        "## Task ID", "## Scientific Goal", "## Current Research State", "## Relevant Equations",
        "## Known Results", "## Failed Approaches", "## Concrete Next Steps", "## Affected Files",
        "## Expected Scientific Results", "## Mandatory Verification Methods", "## Abort Criteria",
        "## Resource Limits", "## Commit Requirements", "## Agent Role Assignments", "## Handoff",
    ]
    for heading in required:
        assert heading in prompt, heading
    assert "T-002" in prompt
    assert "max_cycles_per_day" in prompt
    assert "Zero cost only" in prompt
    assert "Verification Agent" in prompt and "Critic Agent" in prompt


def test_implementation_prompt_for_proposed_task(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    task = next(t for t in store.task_queue["tasks"] if t["id"] == "T-020")
    prompt = build_prompt(task, store, cycle=20, kind="implementation")
    assert "PROPOSED and has no executable experiment yet" in prompt
    assert "experiments/registry.py" in prompt
    assert "T-020" in prompt


def test_write_prompt_creates_file(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    task = next(t for t in store.task_queue["tasks"] if t["id"] == "T-001")
    path = write_prompt(fresh_repo, task, store, cycle=1, kind="executable")
    assert path.exists()
    assert path.parent == fresh_repo / "prompts" / "generated"
    assert path.name.startswith("T-001-")
    assert "T-001" in path.read_text(encoding="utf-8")


def test_director_selection_rules(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    director = DirectorAgent(store, {"budget": {}})
    assert director.select_task()["id"] == "T-001"
    assert director.select_task(mode="planning") is None
    assert director.select_task(task_id="T-010")["id"] == "T-010"
    assert director.select_task(task_id="T-011")["id"] == "T-011"
    assert director.select_task(task_id="T-012")["id"] == "T-012"
    assert director.select_task(task_id="T-013")["id"] == "T-013"
    assert director.select_task(task_id="T-014")["id"] == "T-014"
    assert director.select_task(task_id="T-015")["id"] == "T-015"
    assert director.select_task(task_id="T-016")["id"] == "T-016"
    assert director.select_task(task_id="T-017")["id"] == "T-017"
    assert director.select_task(task_id="T-018")["id"] == "T-018"
    assert director.select_task(task_id="T-019")["id"] == "T-019"
    assert director.select_task(task_id="T-020")["id"] == "T-020"
    store.task_queue["tasks"].append(
        {
            "id": "T-998",
            "title": "unimplemented proposed task",
            "priority": 999,
            "status": "proposed",
            "experiment": None,
        }
    )
    assert director.select_task(task_id="T-998") is None  # proposed tasks have no experiment yet
    import pytest

    with pytest.raises(ValueError):
        director.select_task(task_id="T-999")


def test_infrastructure_agent_reports_no_issues(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=1, llm=DeterministicBackend(), mode="deterministic")
    result = InfrastructureAgent(store, {"budget": {}}).run(ctx)
    assert result["issues"] == []
    assert len(result["workflows_present"]) == 8
    assert result["workflow_validation"]["passed"] is True


def test_critic_audit_keeps_status_and_attaches_audit_check(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=1, llm=DeterministicBackend(), mode="deterministic")
    from mathematics.status import Check, Claim

    claim = Claim(
        id="C-CRIT-1", title="t", statement="s", status="NUMERICALLY_SUPPORTED",
        assumptions=["a"], scope="unit test", evidence=[
            Check("n1", "numeric", True, "ok").to_dict(),
            Check("n2", "numeric", True, "ok").to_dict(),
            Check("c1", "critic", True, "ok").to_dict(),
        ],
    )
    critic = CriticAgent(store, {"budget": {}})
    out = critic.audit(ctx, [claim], {"id": "T-TEST", "title": "test"})
    audited = out["claims"][0]
    assert audited.status == "NUMERICALLY_SUPPORTED"
    assert out["report"]["total_issues"] == 0
    assert any(e["name"] == "critic_agent_audit" and e["passed"] for e in audited.evidence)


def test_archivist_handles_corrupt_registry_and_malformed_memory_shapes(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    store.verified_results = {"claims": "bad"}
    store.failed_approaches = {"approaches": "bad"}
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=2, llm=DeterministicBackend(), mode="deterministic")
    archivist = ArchivistAgent(store, {"budget": {}})

    archivist._merge_verified_results(["bad", {"id": "C-NEW", "status": "UNVERIFIED"}], "now")
    assert [c["id"] for c in store.verified_results["claims"]] == ["C-NEW"]

    (fresh_repo / "hypotheses" / "registry.json").write_text("{not json", encoding="utf-8")
    (fresh_repo / "config" / "research_program.json").write_text("{not json", encoding="utf-8")
    registry = archivist._merge_hypotheses(
        ctx,
        {"hypotheses": ["bad", {"id": "H-NEW", "title": "t", "statement": "s"}]},
        {},
        "now",
    )
    assert [h["id"] for h in registry["hypotheses"]] == ["H-NEW"]
    saved = json.loads((fresh_repo / "hypotheses" / "registry.json").read_text(encoding="utf-8"))
    assert saved["hypotheses"][0]["id"] == "H-NEW"

    approaches = archivist._merge_failures(
        ctx,
        {"failed_approaches": [{"id": "F-1", "title": "bad approach", "description": "d", "reason": "r"}]},
        [],
        "now",
        "T-001",
    )
    assert [a["id"] for a in approaches] == ["F-1"]
    assert store.failed_approaches["approaches"][0]["id"] == "F-1"
    assert list((fresh_repo / "failures").glob("F-1-*.md"))


def test_director_tolerates_corrupt_task_queue_and_empty_registry(fresh_repo, monkeypatch):
    import experiments.registry as registry

    store = MemoryStore(fresh_repo).load()
    store.task_queue = {"tasks": [
        "bad",
        {"status": "proposed"},
        {"id": 5, "status": "proposed"},
        {"id": "T-B", "status": "proposed", "priority": "bad"},
        {"id": "T-A", "status": "proposed", "priority": None},
    ]}
    director = DirectorAgent(store, {"budget": {}})
    task, kind = director.next_task()
    assert task["id"] == "T-A" and kind == "implementation"
    assert director.select_task(task_id="T-A") is None  # proposed task has no executable experiment

    store.task_queue = "corrupt"
    assert director.next_task() == (None, None)
    assert director.select_task() is None

    store.task_queue = {"tasks": [{"id": "T-001", "status": "pending", "experiment": "planck_units"}]}
    monkeypatch.setattr(registry, "EXPERIMENTS", {})
    assert director.next_task() == (None, None)
    assert director.select_task() is None
    assert director.select_task(task_id="T-001") is None
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=1, llm=DeterministicBackend(), mode="deterministic")
    assert director.generate_next_prompt(ctx) == (None, None, None)


def test_critic_tolerates_malformed_evidence_and_empty_claims(fresh_repo):
    from mathematics.status import Claim

    store = MemoryStore(fresh_repo).load()
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=1, llm=DeterministicBackend(), mode="deterministic")
    critic = CriticAgent(store, {"budget": {}})
    claim = Claim(
        id="C-BAD-1", title="t", statement=None, status="NUMERICALLY_SUPPORTED",
        assumptions=None, scope=None, evidence=[
            "bad",
            {"passed": True},
            {"name": "n1", "kind": "numeric", "passed": True},
            {"name": "c1", "kind": "critic", "passed": True},
        ],
    )
    out = critic.audit(ctx, [claim, "not-a-claim"], {})
    assert [c.id for c in out["claims"]] == ["C-BAD-1"]
    issues = out["report"]["claims"]["C-BAD-1"]["issues"]
    assert "empty statement" in issues and "missing scope" in issues
    assert out["report"]["total_issues"] >= 3

    empty = critic.audit(ctx, [], {})
    assert empty["claims"] == [] and empty["report"]["total_issues"] == 0
