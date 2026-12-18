"""Verification Agent: applies the deterministic status engine and property checks."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext
from mathematics.property_tests import run_property_checks
from verification.engine import VerificationEngine


class VerificationAgent(BaseAgent):
    role = "verification"
    description = "Checks mathematical statements with independent methods and the status engine."

    def verify(self, ctx: AgentContext, raw_claims: list[dict]) -> dict:
        engine = VerificationEngine(ctx.cycle)
        claims = []
        for item in raw_claims:
            claim = engine.evaluate(item["claim"], item["checks"])
            claims.append(claim)
        property_checks = run_property_checks()
        ctx.log(self.role, f"evaluated {len(claims)} claims; property checks passed={property_checks['passed']}")
        self.remember(
            ctx,
            notes=[f"evaluated {len(claims)} claims; property checks passed={property_checks['passed']}"],
            stats={"claims_evaluated": len(claims)},
        )
        return {"claims": claims, "property_checks": property_checks}
