"""Deterministic status rules for claims.

The engine never upgrades a claim without passing checks. It implements the
rules in SCIENTIFIC_STANDARDS.md section 4.
"""
from __future__ import annotations

from mathematics.status import Check, Claim, Status, sha256_of, utc_now


class VerificationError(Exception):
    pass


def decide_status(claim: Claim, checks: list[Check]) -> tuple[str, str]:
    """Return (status, reason) for a claim given its checks."""
    if claim.status in (Status.HYPOTHESIS.value, Status.CONJECTURE.value) and not checks:
        return claim.status, "author-assigned status without verification checks"

    refuted = [c for c in checks if c.refutes and c.passed]
    if refuted:
        return Status.REFUTED.value, f"refuted by check '{refuted[0].name}': {refuted[0].detail}"

    essential_failed = [c for c in checks if c.essential and not c.passed]
    if essential_failed:
        names = ", ".join(c.name for c in essential_failed)
        return Status.UNVERIFIED.value, f"essential check(s) failed: {names}"

    passed = [c for c in checks if c.passed]
    if not passed:
        return Status.UNVERIFIED.value, "no passing evidence"

    kinds = {c.kind for c in passed}
    has_formal = bool({"formal", "z3"} & kinds)
    exact_symbolic = bool({"symbolic", "exact"} & kinds)
    independent_exact = bool({"exact", "interval"} & kinds)

    if has_formal and len(passed) >= 2:
        return Status.FORMALLY_VERIFIED.value, "formal proof plus at least one independent check"
    if exact_symbolic and independent_exact and len(passed) >= 2:
        return Status.FORMALLY_VERIFIED.value, "exact symbolic derivation with independent exact/interval confirmation"
    if "numeric" in kinds and len(passed) >= 2:
        return Status.NUMERICALLY_SUPPORTED.value, "numeric evidence with at least two independent checks"
    if "property" in kinds and len(passed) >= 2:
        return Status.NUMERICALLY_SUPPORTED.value, "property-based evidence with at least two independent checks"
    return Status.UNVERIFIED.value, "insufficient independent evidence for a higher status"


class VerificationEngine:
    """Evaluate claims and attach evidence with a reproducibility hash."""

    def __init__(self, cycle: int = 0):
        self.cycle = cycle

    def evaluate(self, claim: Claim, checks: list[Check | dict]) -> Claim:
        normalized: list[Check] = []
        for c in checks:
            if isinstance(c, dict):
                try:
                    normalized.append(Check.from_dict(c))
                except (KeyError, TypeError, ValueError) as exc:
                    raise VerificationError(f"invalid check dict: {exc}") from exc
            elif isinstance(c, Check):
                normalized.append(c)
            else:
                raise VerificationError(f"unsupported check type: {type(c)!r}")
        status, reason = decide_status(claim, normalized)
        claim.status = status
        base_notes = claim.notes.split(" | engine: ")[0].strip() if " | engine: " in claim.notes else claim.notes.strip()
        if base_notes.startswith("engine:"):
            base_notes = ""
        claim.notes = (base_notes + " | " if base_notes else "") + f"engine: {reason}"
        claim.evidence = [c.to_dict() for c in normalized]
        if self.cycle:
            claim.cycle = self.cycle
        claim.updated_at = utc_now()
        claim.reproducibility_hash = claim.compute_hash()
        return claim

    def evaluate_many(self, items: list[tuple[Claim, list[Check | dict]]]) -> list[Claim]:
        return [self.evaluate(claim, checks) for claim, checks in items]


def verify_reproducibility(claim: Claim) -> bool:
    """Check that the stored reproducibility hash matches the claim content."""
    return bool(claim.reproducibility_hash) and claim.reproducibility_hash == claim.compute_hash()


def summarize_claims(claims: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for c in claims:
        counts[c.get("status", "UNVERIFIED")] = counts.get(c.get("status", "UNVERIFIED"), 0) + 1
    return counts


def evidence_fingerprint(claim: dict) -> str:
    return sha256_of({
        "statement": claim.get("statement"),
        "assumptions": claim.get("assumptions"),
        "evidence": claim.get("evidence"),
    })
