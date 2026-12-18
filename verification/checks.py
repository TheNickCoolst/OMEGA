"""Reusable check constructors used by experiments and verification sweeps."""
from __future__ import annotations

import sympy as sp

from mathematics.status import Check
from .z3_checks import run_z3_checks


def symbolic_check(name: str, expr, detail: str = "", data: dict | None = None) -> Check:
    """Pass if expr simplifies exactly to 0."""
    simplified = sp.simplify(sp.expand(sp.sympify(expr)))
    if simplified != 0:
        simplified = sp.simplify(sp.cancel(sp.together(sp.sympify(expr))))
    passed = simplified == 0
    return Check(
        name=name,
        kind="symbolic",
        passed=bool(passed),
        detail=detail or ("residual simplifies to 0" if passed else f"nonzero residual: {simplified}"),
        data={"residual": str(simplified), **(data or {})},
    )


def exact_check(name: str, condition: bool, detail: str = "", data: dict | None = None) -> Check:
    return Check(name=name, kind="exact", passed=bool(condition), detail=detail, data=data or {})


def interval_check(name: str, condition: bool, detail: str = "", data: dict | None = None) -> Check:
    return Check(name=name, kind="interval", passed=bool(condition), detail=detail, data=data or {})


def numeric_check(name: str, condition: bool, detail: str = "", data: dict | None = None) -> Check:
    return Check(name=name, kind="numeric", passed=bool(condition), detail=detail, data=data or {})


def critic_check(name: str, passed: bool, detail: str = "", data: dict | None = None, refutes: bool = False) -> Check:
    return Check(name=name, kind="critic", passed=bool(passed), detail=detail, data=data or {}, refutes=refutes)


def z3_checks_for_task(task_id: str) -> list[Check]:
    if task_id in ("T-001", "T-002"):
        return run_z3_checks()
    return []
