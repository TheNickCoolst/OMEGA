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
    task = next(t for t in store.task_queue["tasks"] if t["id"] == "T-018")
    prompt = build_prompt(task, store, cycle=18, kind="implementation")
    assert "PROPOSED and has no executable experiment yet" in prompt
    assert "experiments/registry.py" in prompt
    assert "T-018" in prompt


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
    assert director.select_task(task_id="T-018") is None  # proposed tasks have no experiment yet
    import pytest

    with pytest.raises(ValueError):
        director.select_task(task_id="T-999")


def test_infrastructure_agent_reports_no_issues(fresh_repo):
    store = MemoryStore(fresh_repo).load()
    ctx = AgentContext(root=fresh_repo, store=store, config={"budget": {}}, cycle=1, llm=DeterministicBackend(), mode="deterministic")
    result = InfrastructureAgent(store, {"budget": {}}).run(ctx)
    assert result["issues"] == []
    assert len(result["workflows_present"]) == 7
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
