"""Critic Agent: audits every claim and actively tries to refute status upgrades."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext
from mathematics.status import Check, Claim
from verification.engine import VerificationEngine


class CriticAgent(BaseAgent):
    role = "critic"
    description = "Tries to refute claims: evidence audit, assumptions, scope and counterexample checks."

    def _audit(self, claim: Claim) -> list[str]:
        issues: list[str] = []
        raw_evidence = claim.evidence if isinstance(claim.evidence, (list, tuple)) else []
        evidence = [e for e in raw_evidence if isinstance(e, dict)]
        passed = [e for e in evidence if e.get("passed")]
        failed = [e for e in evidence if e.get("essential", True) and not e.get("passed")]
        kinds = {e.get("kind") for e in passed}
        statement = claim.statement if isinstance(claim.statement, str) else ""
        scope = claim.scope if isinstance(claim.scope, str) else ""
        assumptions = claim.assumptions if isinstance(claim.assumptions, (list, tuple)) else []
        if not statement.strip():
            issues.append("empty statement")
        if not assumptions:
            issues.append("missing assumptions")
        if not scope.strip():
            issues.append("missing scope")
        if failed:
            issues.append(f"essential check(s) failed: {[e.get('name') for e in failed]}")
        if not passed:
            issues.append("no passing evidence")
        refute_evidence = any(e.get("refutes") and e.get("passed") for e in passed)
        if claim.status == "FORMALLY_VERIFIED":
            formal_ok = bool({"formal", "z3"} & kinds) or (bool({"symbolic", "exact"} & kinds) and bool({"exact", "interval"} & kinds))
            if not formal_ok:
                issues.append("FORMALLY_VERIFIED without formal or exact-symbolic+exact/interval evidence")
            if len(passed) < 2:
                issues.append("FORMALLY_VERIFIED with fewer than two independent passing checks")
            if refute_evidence:
                issues.append("refutation evidence present despite FORMALLY_VERIFIED")
        elif claim.status == "NUMERICALLY_SUPPORTED":
            numeric_passes = [e for e in passed if e.get("kind") in ("numeric", "property")]
            if len(passed) < 2 or not numeric_passes:
                issues.append("NUMERICALLY_SUPPORTED without at least two passing numeric checks")
            if refute_evidence:
                issues.append("refutation evidence present despite NUMERICALLY_SUPPORTED")
        elif claim.status == "REFUTED":
            if not refute_evidence:
                issues.append("REFUTED without a passing refutation check")
        if not any(e.get("kind") == "critic" for e in evidence):
            issues.append("no critic check attached by the experiment")
        return issues

    def audit(self, ctx: AgentContext, claims: list[Claim], task: dict) -> dict:
        engine = VerificationEngine(ctx.cycle)
        updated: list[Claim] = []
        report: dict = {"claims": {}, "refutations": [], "total_issues": 0}
        raw_claims = claims if isinstance(claims, (list, tuple)) else []
        claim_list = [claim for claim in raw_claims if isinstance(claim, Claim)]
        for claim in claim_list:
            issues = self._audit(claim)
            status_before = claim.status
            detail = (
                "Critic audit passed: status, evidence kinds, assumptions and scope are consistent."
                if not issues
                else "Critic audit found issues: " + "; ".join(issues)
            )
            audit_check = Check(
                name="critic_agent_audit",
                kind="critic",
                passed=not issues,
                essential=True,
                detail=detail,
                data={"issues": issues, "status_before": status_before},
            )
            raw_evidence = claim.evidence if isinstance(claim.evidence, (list, tuple)) else []
            existing_checks = []
            for entry in raw_evidence:
                if isinstance(entry, dict) and isinstance(entry.get("name"), str) and entry.get("name"):
                    try:
                        existing_checks.append(Check.from_dict(entry))
                    except (KeyError, TypeError, ValueError):
                        continue
            checks = existing_checks + [audit_check]
            new_claim = engine.evaluate(claim, checks)
            report["claims"][claim.id] = {
                "issues": issues,
                "status_before": status_before,
                "status_after": new_claim.status,
                "reproducibility_hash": new_claim.reproducibility_hash,
            }
            if new_claim.status == "REFUTED":
                report["refutations"].append(claim.id)
            report["total_issues"] += len(issues)
            updated.append(new_claim)
        task_id = task.get("id") if isinstance(task, dict) else None
        ctx.log(self.role, f"audited {len(updated)} claims; issues={report['total_issues']}; refuted={report['refutations']}")
        self.remember(
            ctx,
            notes=[f"{task_id}: audited {len(updated)} claims, issues={report['total_issues']}, refuted={report['refutations']}"],
            stats={"audits": 1},
        )
        return {"claims": updated, "report": report}
