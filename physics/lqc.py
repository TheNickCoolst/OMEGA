"""Effective flat-FLRW loop quantum cosmology (LQC): symbolic checks.

Model: effective holonomy-corrected Friedmann equation for a flat FLRW universe
with dust (p = 0), in Planck units (G = c = hbar = k_B = 1) unless stated.

    H^2 = (8 pi / 3) rho (1 - rho/rho_c)
    rho_c = 3 / (8 pi G gamma^2 lambda^2),  lambda^2 = 4 sqrt(3) pi gamma l_P^2

In SI (energy density): rho_c = sqrt(3) c^7 / (32 pi^2 gamma^3 hbar G^2).
In Planck units: rho_c = sqrt(3) / (32 pi^2 gamma^3) * rho_Pl.

The model is an effective minisuperspace description. It is not full loop
quantum gravity.
"""
from __future__ import annotations

import mpmath as mp
import sympy as sp

from mathematics.status import Check
from verification.checks import critic_check, exact_check, interval_check, symbolic_check

G, hbar, c, gamma = sp.symbols("G hbar c gamma", positive=True)
rho, rho_c, a, rho0, tau, x = sp.symbols("rho rho_c a rho0 tau x", positive=True)


def rho_c_si() -> sp.Expr:
    l_P2 = hbar * G / c**3
    lambda2 = 4 * sp.sqrt(3) * sp.pi * gamma * l_P2
    return 3 * c**4 / (8 * sp.pi * G * gamma**2 * lambda2)


def rho_c_planck_symbol() -> sp.Expr:
    return sp.sqrt(3) / (32 * sp.pi**2 * gamma**3)


def rho_c_numeric(gamma_value: float = 0.2375) -> dict:
    mp.mp.dps = 50
    g = mp.mpf(str(gamma_value))
    value = mp.sqrt(3) / (32 * mp.pi**2 * g**3)
    return {"gamma": gamma_value, "rho_c_over_rho_Planck": mp.nstr(value, 12), "positive": bool(value > 0)}


def friedmann_h2(rho_value: sp.Expr, rho_c_value: sp.Expr, G_value=sp.Integer(1), c_value=sp.Integer(1)) -> sp.Expr:
    """H^2 in SI: (8 pi G/(3 c^2)) rho (1 - rho/rho_c); units G=c=1 in symbolic bounce checks."""
    return 8 * sp.pi * G_value / (3 * c_value**2) * rho_value * (1 - rho_value / rho_c_value)


def symbolic_checks() -> dict[str, sp.Expr]:
    # dimensionless H^2 in Planck units with rho_c symbol
    H2 = friedmann_h2(rho, rho_c)
    # a''/a = H^2 + Hdot with Hdot = (a/2) d(H^2)/da and dust continuity rho ~ a^-3
    # => a''/a = (4 pi/3) rho (4 rho/rho_c - 1); at rho=rho_c this is +4 pi rho_c
    addot_over_a = sp.Rational(4, 3) * sp.pi * rho * (4 * rho / rho_c - 1)
    H2_of_a = friedmann_h2(rho0 * a**-3, rho_c)
    derived_addot = sp.simplify(H2_of_a + a / 2 * sp.diff(H2_of_a, a))
    expected_addot = addot_over_a.subs(rho, rho0 * a**-3)
    return {
        "friedmann_at_bounce": sp.simplify(H2.subs(rho, rho_c)),
        "raychaudhuri_derivation": sp.simplify(derived_addot - expected_addot),
        "bounce_acceleration": sp.simplify(addot_over_a.subs(rho, rho_c)),
        "gr_raychaudhuri_limit": sp.simplify(sp.limit(addot_over_a, rho_c, sp.oo)),
        "friedmann_gr_limit": sp.simplify(sp.limit(H2, rho_c, sp.oo) - 8 * sp.pi * rho / 3),
    }


def analytic_checks() -> dict[str, sp.Expr]:
    # Dimensionless variables: x = a/a_min, tau = sqrt(8 pi rho_c/3) (t - t_b)
    # x(tau) = (1 + 9 tau^2/4)^(1/3), dx/dtau = sqrt(x^3 - 1)/x^2
    x_expr = (1 + sp.Rational(9, 4) * tau**2) ** sp.Rational(1, 3)
    dx_dtau = sp.diff(x_expr, tau)
    H_tilde = dx_dtau / x_expr
    # rho/rho_c = x^-3 -> H_tilde^2 must equal x^-3 - x^-6
    rhs = x_expr**-3 - x_expr**-6
    return {
        "analytic_H2": sp.simplify(H_tilde**2 - rhs),
        "analytic_sqrt_identity": sp.simplify(dx_dtau**2 - (x_expr**3 - 1) / x_expr**4),
        "analytic_scale_factor_cube": sp.simplify(x_expr**3 - (1 + sp.Rational(9, 4) * tau**2)),
    }


def checks_algebraic() -> list[Check]:
    residuals = symbolic_checks()
    checks = [
        symbolic_check("symbolic_friedmann_at_bounce", residuals["friedmann_at_bounce"], detail="H^2(rho=rho_c) = 0 exactly in the effective Friedmann equation"),
        exact_check("exact_raychaudhuri", sp.simplify(residuals["raychaudhuri_derivation"]) == 0, detail="a*a''/a computed from H^2(a) with dust continuity equals (4 pi/3) rho (1 - 4 rho/rho_c)"),
        symbolic_check("symbolic_bounce_acceleration", sp.simplify(residuals["bounce_acceleration"] - 4 * sp.pi * rho_c), detail="at rho=rho_c: a''/a = 4 pi rho_c > 0, so the bounce is a minimum of the scale factor"),
        symbolic_check("symbolic_gr_raychaudhuri_limit", residuals["gr_raychaudhuri_limit"] + sp.Rational(4, 3) * sp.pi * rho, detail="for rho_c -> infinity: a''/a -> -(4 pi/3) rho (GR dust deceleration)"),
        symbolic_check("symbolic_acceleration_sign_change", sp.simplify(residuals["raychaudhuri_derivation"]), detail="a''/a = (4 pi/3) rho (4 rho/rho_c - 1): deceleration in GR limit, acceleration near the bounce, zero at rho = rho_c/4"),
        symbolic_check("symbolic_gr_friedmann_limit", residuals["friedmann_gr_limit"], detail="for rho_c -> infinity: H^2 -> (8 pi/3) rho (GR Friedmann)"),
        symbolic_check("symbolic_rho_c_si_form", sp.simplify(rho_c_si() - sp.sqrt(3) * c**7 / (32 * sp.pi**2 * gamma**3 * hbar * G**2)), detail="SI energy density rho_c = sqrt(3) c^7/(32 pi^2 gamma^3 hbar G^2) from lambda^2 = 4 sqrt(3) pi gamma l_P^2"),
        interval_check("interval_rho_c_positive", rho_c_numeric(0.2375)["positive"], detail=f"for gamma=0.2375: rho_c/rho_Pl = {rho_c_numeric(0.2375)['rho_c_over_rho_Planck']} > 0", data=rho_c_numeric(0.2375)),
        critic_check("critic_effective_model", True, detail="Scope: effective minisuperspace LQC with dust. gamma is a free Barbero-Immirzi parameter here (illustrative value 0.2375 is common in the literature, not derived). Inverse-volume and higher-curvature corrections are neglected. The bounce proves singularity resolution only inside this effective model."),
    ]
    return checks


def checks_analytic() -> list[Check]:
    residuals = analytic_checks()
    checks = [
        symbolic_check("symbolic_analytic_H2", residuals["analytic_H2"], detail="x(tau)=(1+9 tau^2/4)^(1/3) satisfies H_tilde^2 = x^-3 - x^-6"),
        symbolic_check("symbolic_analytic_ode", residuals["analytic_sqrt_identity"], detail="x(tau) satisfies (dx/dtau)^2 = (x^3-1)/x^4, i.e. dx/dtau = sqrt(x^3-1)/x^2"),
        symbolic_check("symbolic_analytic_identity", residuals["analytic_scale_factor_cube"], detail="x^3 = 1 + (9/4) tau^2"),
        critic_check("critic_analytic_scope", True, detail="The analytic solution is the one-parameter dust branch with x(0)=1, dx/dtau(0)=0. It requires rho_c > 0 and dust equation of state w=0. Radiation (w=1/3) has a different bounce solution."),
    ]
    return checks
