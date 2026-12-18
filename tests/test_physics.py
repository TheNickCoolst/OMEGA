"""Tests for the symbolic physics modules."""
from __future__ import annotations

import sympy as sp

from physics import black_hole_thermo as bh
from physics import gauge_noether as gn
from physics import lqc
from physics import planck_units as pu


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
