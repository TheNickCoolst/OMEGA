"""Tests for T-007: thermodynamic derivation of the Einstein coupling."""
from __future__ import annotations

import sympy as sp

from experiments.exp_jacobson import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from physics import jacobson_thermo as jt
from verification.engine import VerificationEngine


def test_jacobson_symbolic_residuals_vanish():
    residuals = jt.symbolic_residuals()
    assert len(residuals) == 4
    for name, expr in residuals.items():
        assert sp.simplify(expr) == 0, f"{name}: {sp.simplify(expr)}"


def test_jacobson_coupling_is_eight_pi_and_dimensionally_consistent():
    coeff = jt.einstein_coupling_natural_units()
    assert sp.simplify(coeff - 8 * sp.pi) == 0
    assert jt.raychaudhuri_series_residual() == 0
    checks = jt.checks_algebra()
    assert len(checks) >= 6
    for check in checks:
        assert check.passed is True, f"{check.name}: {check.detail}"


def test_jacobson_scope_checks_attached():
    scope = jt.checks_scope()
    assert all(c.kind == "critic" and c.passed for c in scope)


def test_jacobson_experiment_is_registered_and_verified():
    assert EXPERIMENTS.get("jacobson_thermo") is run
    out = run({"id": "T-007"}, {"cycle": 8})
    assert len(out["claims"]) == 1
    item = out["claims"][0]
    engine = VerificationEngine(8)
    claim = engine.evaluate(item["claim"], item["checks"])
    assert claim.id == "C-JAC-1"
    assert claim.status == "FORMALLY_VERIFIED"
    assert claim.reproducibility_hash
    assert any(e["kind"] == "critic" for e in claim.evidence)
    assert len([e for e in claim.evidence if e["passed"]]) >= 2
    assert "HYPOTHESIS" in out["theory"]["markdown"]
