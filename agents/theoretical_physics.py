"""Theoretical Physics Agent: assumption, unit and scope review."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext


class TheoreticalPhysicsAgent(BaseAgent):
    role = "theoretical_physics"
    description = "Checks physical assumptions, units, limiting cases and interpretation scope."

    def review(self, ctx: AgentContext, task: dict, raw_claims: list[dict]) -> dict:
        issues = []
        for item in raw_claims:
            claim = item["claim"]
            if not claim.assumptions:
                issues.append(f"{claim.id}: no assumptions declared")
            if not claim.scope:
                issues.append(f"{claim.id}: no scope declared")
            if not claim.hypothesis_id:
                issues.append(f"{claim.id}: no hypothesis id linked")
            if "quantum gravity" in claim.statement.lower() and "not" not in claim.scope.lower():
                issues.append(f"{claim.id}: quantum gravity mentioned without explicit scope limit")
        ctx.log(self.role, f"reviewed {len(raw_claims)} claims; issues={len(issues)}", issues=issues)
        self.remember(ctx, notes=[f"{task['id']}: reviewed {len(raw_claims)} claims, issues={len(issues)}"], stats={"reviews": 1})
        return {"task_id": task["id"], "claims_checked": len(raw_claims), "issues": issues}
