"""Tests for exact dimensional analysis, interval arithmetic and property checks."""
from __future__ import annotations

from fractions import Fraction

import mpmath as mp
import numpy as np
import pytest
import sympy as sp

from mathematics import intervals as ivmath
from mathematics import symbolic
from mathematics.dimensions import (
    DIM_ENERGY,
    DIM_GRAVITY_G,
    DIM_HBAR,
    DIM_LENGTH,
    DIM_MASS,
    DIM_SPEED_C,
    DIM_TIME,
    Dim,
    apply_exponents,
    determinant,
    dimensionless_combinations,
    solve_exponents,
)
from mathematics.numerics import power_law_fit, spectral_dimension_from_return_probability
from mathematics.property_tests import run_property_checks
from simulations import spectral_dimension as sd

BASIS = {"G": DIM_GRAVITY_G, "hbar": DIM_HBAR, "c": DIM_SPEED_C}


def test_dimension_matrix_determinant_is_two():
    assert determinant(BASIS) == Fraction(2)


def test_planck_exponents_unique_and_exact():
    expected = {
        DIM_LENGTH: {"G": Fraction(1, 2), "hbar": Fraction(1, 2), "c": Fraction(-3, 2)},
        DIM_TIME: {"G": Fraction(1, 2), "hbar": Fraction(1, 2), "c": Fraction(-5, 2)},
        DIM_MASS: {"G": Fraction(-1, 2), "hbar": Fraction(1, 2), "c": Fraction(1, 2)},
        DIM_ENERGY: {"G": Fraction(-1, 2), "hbar": Fraction(1, 2), "c": Fraction(5, 2)},
    }
    for target, exps in expected.items():
        res = solve_exponents(BASIS, target)
        assert res.consistent and res.unique
        assert res.exponents == exps
        assert apply_exponents(BASIS, exps) == target


def test_no_dimensionless_combination_of_g_hbar_c():
    assert dimensionless_combinations(BASIS) == []


def test_dim_group_operations():
    a = Dim.make(M=1, L=2, T=-1)
    b = Dim.make(M=-1, L=3, T=-2)
    assert a * b == Dim.make(L=5, T=-3)
    assert (a * b) / b == a
    assert Dim.make() == Dim()
    assert Dim().is_dimensionless()


def test_interval_arithmetic_bounds():
    iv = ivmath.iv_value_unc(5.0, 0.1)
    lo, hi = ivmath.bounds(iv)
    assert lo < 5.0 < hi
    assert abs((hi - lo) / 10.0 - 0.02) < 1e-6
    assert ivmath.contains(iv, 5.0)
    assert ivmath.is_positive(iv)
    assert not ivmath.contains_zero(iv)
    assert ivmath.overlaps(iv, ivmath.iv_value_unc(5.05, 0.02))


def test_symbolic_helpers():
    x, y = sp.symbols("x y", positive=True)
    assert symbolic.is_zero(sp.simplify((x + y) ** 2 - x**2 - 2 * x * y - y**2))
    assert symbolic.residual(sp.sin(x) ** 2 + sp.cos(x) ** 2, 1) is not None
    sol = symbolic.solve_linear_rational([[2, 1], [1, -1]], [5, 1])
    assert sol == [sp.Rational(2), sp.Rational(1)]


def test_numerics_power_law_fit_recovers_exponent():
    xs = [10 ** (i / 10) for i in range(21)]
    ys = [3.0 * (x ** -1.5) for x in xs]
    fit = power_law_fit(xs, ys)
    assert abs(fit["slope"] + 1.5) < 1e-9
    assert fit["r2"] > 0.999999
    d_s = spectral_dimension_from_return_probability(xs, ys, xs[0], xs[-1])
    assert abs(d_s["d_s"] - 3.0) < 1e-6


def test_property_checks_pass_deterministically():
    res1 = run_property_checks()
    res2 = run_property_checks()
    assert res1["passed"] is True
    assert len(res1["checks"]) == 3
    assert res1 == res2


def test_spectral_dimension_suite_is_deterministic_and_bounded():
    first = sd.lattice_spectral_dimension(3, 16)
    second = sd.lattice_spectral_dimension(3, 16)
    assert first == second
    assert first["window"] == [10.0, first["window"][1]]
    assert abs(first["d_s"] - 3.0) < 0.2
    small = sd.er_graph_control(N=120, mean_degree=8.0, seed=7)
    again = sd.er_graph_control(N=120, mean_degree=8.0, seed=7)
    assert small == again


def test_spectral_dimension_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="d must be"):
        sd.lattice_eigenvalues(0, 4)
    with pytest.raises(ValueError, match="L must be"):
        sd.lattice_eigenvalues(2, 1)
    with pytest.raises(ValueError, match="d must be"):
        sd.lattice_eigenvalues(2.5, 4)
    with pytest.raises(ValueError, match="L must be"):
        sd.lattice_spectral_dimension(2, 1)
    with pytest.raises(ValueError, match="n_sigmas"):
        sd.lattice_spectral_dimension(2, 8, n_sigmas=1)
    with pytest.raises(ValueError, match="sigma_min"):
        sd.lattice_spectral_dimension(2, 8, sigma_min=0.0)
    with pytest.raises(ValueError, match="upper_divisor"):
        sd.lattice_spectral_dimension(2, 8, upper_divisor=-1.0)


def test_spectral_dimension_helpers_reject_malformed_arrays_and_graphs():
    with pytest.raises(ValueError, match="empty"):
        sd.return_probability_from_eigenvalues([], [1.0])
    with pytest.raises(ValueError, match="finite"):
        sd.return_probability_from_eigenvalues([0.0, np.nan], [1.0])
    with pytest.raises(ValueError, match="non-negative"):
        sd.return_probability_from_eigenvalues([0.0, 1.0], [-1.0])
    with pytest.raises(ValueError, match="square"):
        sd.normalized_laplacian_eigenvalues([[0, 1, 2], [1, 0, 3]])
    with pytest.raises(ValueError, match="finite"):
        sd.normalized_laplacian_eigenvalues([[0, np.inf], [np.inf, 0]])
    with pytest.raises(ValueError, match="N must be"):
        sd.er_graph_control(N=1)
    with pytest.raises(ValueError, match="mean_degree"):
        sd.er_graph_control(N=10, mean_degree=-1.0)
    with pytest.raises(ValueError, match="mean_degree"):
        sd.er_graph_control(N=10, mean_degree=100.0)
    with pytest.raises(ValueError, match="seed"):
        sd.er_graph_control(N=10, mean_degree=2.0, seed=-1)
    with pytest.raises(ValueError, match="L_values"):
        sd.lattice_convergence(2, [])
    with pytest.raises(ValueError, match="L must be"):
        sd.lattice_convergence(2, [8, 1])
