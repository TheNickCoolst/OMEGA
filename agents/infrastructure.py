"""Infrastructure Agent: memory schema, budget and workflow health."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext
from orchestrator.state import REQUIRED_MEMORY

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


class InfrastructureAgent(BaseAgent):
    role = "infrastructure"
    description = "Monitors workflows, memory schema, tests and technical continuation."

    def run(self, ctx: AgentContext) -> dict:
        issues = []
        errors = self.store.validate()
        for err in errors:
            issues.append(f"memory schema: {err}")
        for name in REQUIRED_MEMORY:
            if not (ctx.root / "memory" / name).exists():
                issues.append(f"missing memory/{name}")
        wf_dir = ctx.root / ".github" / "workflows"
        present = sorted(p.name for p in wf_dir.glob("*.yml")) if wf_dir.exists() else []
        for name in REQUIRED_WORKFLOWS:
            if name not in present:
                issues.append(f"missing workflow: {name}")
        workflow_validation = None
        if present:
            try:
                from scripts.check_workflows import validate_all

                workflow_validation = validate_all(ctx.root)
                if not workflow_validation.get("passed", False):
                    for err in workflow_validation.get("errors", [])[:5]:
                        issues.append(f"workflow validation: {err}")
            except Exception as exc:  # noqa: BLE001
                issues.append(f"workflow validation unavailable: {type(exc).__name__}: {exc}")
        ctx.log(self.role, f"checked memory and {len(present)} workflows; issues={len(issues)}", issues=issues)
        self.remember(ctx, notes=[f"checked {len(present)} workflows; issues={len(issues)}"], stats={"checks": 1})
        return {"issues": issues, "workflows_present": present, "workflow_validation": workflow_validation}
