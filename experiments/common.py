"""Shared helpers for experiment modules."""
from __future__ import annotations

from mathematics.status import Check, Claim


def make_claim(
    claim_id: str,
    title: str,
    statement: str,
    assumptions: list[str],
    scope: str,
    task_id: str,
    hypothesis_id: str = "",
    notes: str = "",
) -> Claim:
    return Claim(
        id=claim_id,
        title=title,
        statement=statement,
        assumptions=list(assumptions),
        scope=scope,
        task_id=task_id,
        hypothesis_id=hypothesis_id,
        notes=notes,
    )


def as_checks(checks: list) -> list[Check]:
    out = []
    for c in checks:
        out.append(Check.from_dict(c) if isinstance(c, dict) else c)
    return out
