"""Tests for the symbolic physics modules."""
from __future__ import annotations

import pytest
import sympy as sp

from physics import black_hole_thermo as bh
from physics import gauge_noether as gn
from physics import lqc
from physics import planck_units as pu
from simulations import lqc_numeric


def test_planck_dimensional_analysis():
    dim = pu.dimensional_analysis()
    assert dim["determinant"] == "2"
    assert dim["nullspace_dimensionless_combinations"] == []
    assert dim["solutions"]["l_P"]["exponents"] == {"G": "1/2", "hbar": "1/2", "c": "-3/2"}
    assert dim["solutions"]["t_P"]["exponents"] == {"G": "1/2", "hbar": "1/2", "c": "-5/2"}
    assert dim["solutions"]["m_P"]["exponents"] == {"G": "-1/2", "hbar": "1/2", "c": "1/2"}
    assert dim["solutions"]["E_P"]["exponents"] == {"G": "-1/2", "hbar": "1/2", "c": "5/2"}


def test_planck_symbolic_relations_vanish():
    rel = pu.symbolic_relations()
    assert len(rel) == 6
    assert all(value == "0" for value in rel.values())


def test_planck_checks_all_pass():
    for check in pu.checks_dimensional_uniqueness() + pu.checks_relations() + pu.checks_numeric_values():
        assert check.passed is True, f"{check.name}: {check.detail}"


def test_black_hole_symbolic_identities():
    residuals = bh.symbolic_checks()
    for name, expr in residuals.items():
        assert sp.simplify(expr) == 0, f"{name} residual {sp.simplify(expr)}"
    for check in bh.checks_thermodynamics() + bh.checks_bekenstein() + bh.checks_numeric():
        assert check.passed is True, f"{check.name}: {check.detail}"


def test_lqc_symbolic_checks():
    sym = lqc.symbolic_checks()
    assert sp.simplify(sym["friedmann_at_bounce"]) == 0
    assert sp.simplify(sym["raychaudhuri_derivation"]) == 0
    assert sp.simplify(sym["bounce_acceleration"] - 4 * sp.pi * lqc.rho_c) == 0
    assert sp.simplify(sym["gr_raychaudhuri_limit"] + sp.Rational(4, 3) * sp.pi * lqc.rho) == 0
    assert sp.simplify(sym["friedmann_gr_limit"]) == 0
    for name, expr in lqc.analytic_checks().items():
        assert sp.simplify(expr) == 0, f"{name} residual {sp.simplify(expr)}"
    for check in lqc.checks_algebraic() + lqc.checks_analytic():
        assert check.passed is True, f"{check.name}: {check.detail}"
    rho_c = lqc.rho_c_numeric(0.2375)
    assert rho_c["positive"] is True
    assert float(rho_c["rho_c_over_rho_Planck"]) > 0


def test_gauge_noether_global_and_local_checks():
    g = gn.global_symmetry_checks()
    assert sp.simplify(g["global_variation"]) == 0
    assert sp.simplify(g["divergence_on_shell_identity"]) == 0
    assert sp.simplify(g["divergence_with_eom_zero"]) == 0
    loc = gn.local_gauge_checks()
    assert sp.simplify(loc["gauged_local_variation"]) == 0
    assert sp.simplify(loc["naive_local_variation"]) != 0
    assert loc["naive_local_has_alpha_derivative_terms"] is True
    assert sp.simplify(loc["naive_global_variation"]) == 0
    for check in gn.checks_global_noether() + gn.checks_local_gauge():
        assert check.passed is True, f"{check.name}: {check.detail}"


def test_lqc_numeric_rejects_invalid_ode_parameters():
    with pytest.raises(ValueError, match="tau_max"):
        lqc_numeric.solve_bounce(tau_max=0.0)
    with pytest.raises(ValueError, match="tau_max"):
        lqc_numeric.solve_bounce(tau_max=float("nan"))
    with pytest.raises(ValueError, match="n_points"):
        lqc_numeric.solve_bounce(n_points=2)
    with pytest.raises(ValueError, match="n_points"):
        lqc_numeric.solve_bounce(n_points=10.5)
    with pytest.raises(ValueError, match="rtol"):
        lqc_numeric.solve_bounce(rtol=0.0)
    with pytest.raises(ValueError, match="atol"):
        lqc_numeric.solve_bounce(atol=float("inf"))


def test_lqc_unimodal_minimum_handles_edge_inputs():
    assert lqc_numeric.is_unimodal_minimum([]) is False
    assert lqc_numeric.is_unimodal_minimum([1.0, 2.0]) is False
    assert lqc_numeric.is_unimodal_minimum([2.0, float("nan"), 2.0]) is False
    assert lqc_numeric.is_unimodal_minimum([2.0, float("inf"), 2.0]) is False
    with pytest.raises(ValueError, match="1D"):
        lqc_numeric.is_unimodal_minimum([[2.0, 1.0, 2.0]])
    with pytest.raises(ValueError, match="atol"):
        lqc_numeric.is_unimodal_minimum([3.0, 2.0, 3.0], atol=-1.0)
    with pytest.raises(ValueError, match="numeric"):
        lqc_numeric.is_unimodal_minimum(["bad", "data", "here"])
    result = lqc_numeric.solve_bounce(tau_max=1.0, n_points=21)
    assert result["x_unimodal_minimum"] is True
