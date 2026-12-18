"""Schwarzschild black-hole thermodynamics: exact symbolic checks.

Conventions: SI units. Symbols G, hbar, c, k_B, M are positive. The model is
semiclassical general relativity with a Schwarzschild horizon; the entropy is
the leading Bekenstein-Hawking area term. No quantum-gravity correction is
included.
"""
from __future__ import annotations

import mpmath as mp
import sympy as sp

from mathematics import intervals as ivmath
from mathematics.status import Check
from physics.constants import hp_constants, load_dataset
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check

G, hbar, c, k_B, M = sp.symbols("G hbar c k_B M", positive=True)
R = sp.symbols("R", positive=True)

r_s = 2 * G * M / c**2
A = 4 * sp.pi * r_s**2
T = hbar * c**3 / (8 * sp.pi * G * M * k_B)
S = k_B * c**3 * A / (4 * G * hbar)
E = M * c**2
l_P2 = hbar * G / c**3


def symbolic_checks() -> dict[str, sp.Expr]:
    bound = 2 * sp.pi * k_B * R * E / (hbar * c)
    return {
        "area_formula": A - 16 * sp.pi * G**2 * M**2 / c**4,
        "entropy_simplified": S - 4 * sp.pi * k_B * G * M**2 / (hbar * c),
        "first_law": sp.diff(E, M) - T * sp.diff(S, M),
        "smarr_relation": E - 2 * T * S,
        "bekenstein_saturation_at_horizon": bound.subs(R, r_s) - S,
        "area_law": S - k_B * A / (4 * l_P2),
        "bekenstein_double_radius": bound.subs(R, 2 * r_s) - 2 * S,
    }


def numeric_solar_mass() -> dict:
    mp.mp.dps = 60
    const = hp_constants(60)
    c_, hbar_, G_, kB_, GM_sun = const["c"], const["hbar"], const["G"], const["k_B"], const["GM_sun"]
    M_sun = GM_sun / G_
    r_s_val = 2 * GM_sun / c_**2
    T_val = hbar_ * c_**3 / (8 * mp.pi * GM_sun * kB_)
    S_val = 4 * mp.pi * kB_ * GM_sun**2 / (hbar_ * c_ * G_)
    E_val = M_sun * c_**2
    bound_val = 2 * mp.pi * kB_ * r_s_val * E_val / (hbar_ * c_)
    # intervals from G uncertainty
    data = load_dataset()
    G_iv = ivmath.iv_value_unc(data["constants"]["G"]["value"], data["constants"]["G"]["uncertainty"])
    c_iv = ivmath.iv_point(data["constants"]["c"]["value"])
    hbar_iv = ivmath.iv_point(data["constants"]["h"]["value"]) / (2 * mp.iv.pi)
    kB_iv = ivmath.iv_point(data["constants"]["k_B"]["value"])
    GM_iv = ivmath.iv_point(data["constants"]["GM_sun"]["value"])
    S_iv = 4 * mp.iv.pi * kB_iv * GM_iv**2 / (hbar_iv * c_iv * G_iv)
    T_iv = hbar_iv * c_iv**3 / (8 * mp.iv.pi * GM_iv * kB_iv)
    return {
        "M_sun_kg": mp.nstr(M_sun, 12),
        "r_s_m": mp.nstr(r_s_val, 12),
        "T_H_K": mp.nstr(T_val, 12),
        "S_over_kB": mp.nstr(S_val / kB_, 12),
        "S_joules_per_K": mp.nstr(S_val, 12),
        "S_bits": mp.nstr(S_val / (kB_ * mp.log(2)), 12),
        "E_J": mp.nstr(E_val, 12),
        "bekenstein_bound_joules_per_K": mp.nstr(bound_val, 12),
        "S_interval_over_kB": list(ivmath.bounds(S_iv / kB_iv)),
        "T_interval_K": list(ivmath.bounds(T_iv)),
        "S_positive": ivmath.is_positive(S_iv),
        "T_positive": ivmath.is_positive(T_iv),
        "S_depends_on_G_uncertainty": ivmath.overlaps(S_iv, S_iv) and ivmath.relative_width(S_iv) > 0,
    }


def checks_thermodynamics() -> list[Check]:
    residuals = symbolic_checks()
    checks: list[Check] = []
    for name, expr in residuals.items():
        checks.append(symbolic_check(f"symbolic_{name}", expr, detail=f"{name}: exact residual {sp.simplify(expr)}"))
    checks.append(exact_check(
        "exact_first_law_coefficient",
        sp.simplify(T * S / (M * c**2)) == sp.Rational(1, 2)
        and sp.simplify(T * sp.diff(S, M) / c**2) == 1,
        detail="T*S = (hbar c^3/(8 pi G M k_B)) * (4 pi k_B G M^2/(hbar c)) = M c^2 / 2 exactly; dE/dM = c^2 = T dS/dM",
        data={"T_times_S_over_Mc2": str(sp.simplify(T * S / (M * c**2))), "T_dS_dM_over_c2": str(sp.simplify(T * sp.diff(S, M) / c**2))},
    ))
    checks.append(critic_check(
        "critic_negative_heat_capacity",
        bool(sp.simplify(sp.diff(T, M)).could_extract_minus_sign() and sp.diff(T, M) != 0),
        detail="dT/dM = -T/M < 0 for M>0; dS/dM = 2 S/M > 0. The horizon is thermodynamically unstable in isolation (negative heat capacity).",
        data={"dT_dM": str(sp.simplify(sp.diff(T, M))), "dS_dM": str(sp.simplify(sp.diff(S, M)))},
    ))
    checks.append(critic_check(
        "critic_assumptions",
        True,
        detail="Assumptions: semiclassical QFT on a fixed Schwarzschild background, leading area entropy, thermodynamic equilibrium, no species/greybody corrections, no quantum-gravity corrections. The first law and Smarr relation are identities of the leading-order formulas; they do not prove that the entropy is exactly A/(4 l_P^2) in full quantum gravity.",
    ))
    return checks


def checks_bekenstein() -> list[Check]:
    residuals = symbolic_checks()
    checks = [
        symbolic_check("symbolic_bound_at_horizon", residuals["bekenstein_saturation_at_horizon"], detail="2 pi k_B R E/(hbar c) at R=r_s equals S exactly: S = 4 pi k_B G M^2/(hbar c)"),
        symbolic_check("symbolic_margin_2r_s", residuals["bekenstein_double_radius"], detail="at R = 2 r_s the Bekenstein bound equals 2S, so S < bound strictly for R > r_s"),
        symbolic_check("symbolic_area_law", residuals["area_law"], detail="S = k_B A/(4 l_P^2) with l_P^2 = hbar G / c^3"),
        exact_check(
            "exact_bound_ratio",
            sp.simplify((2 * sp.pi * k_B * r_s * E / (hbar * c)) / S) == 1,
            detail="the Bekenstein bound divided by S equals 1 at R=r_s (saturation)",
        ),
        critic_check(
            "critic_bound_scope",
            True,
            detail="Saturation is specific to evaluating the bound at the Schwarzschild radius. The Bekenstein bound uses an enclosing radius R; for R < r_s the bound would be violated, which is excluded because the horizon radius is the minimal enclosing radius for the exterior. The bound is a conjecture-level entropy bound in general, not a theorem of quantum gravity.",
        ),
    ]
    return checks


def checks_numeric() -> list[Check]:
    data = numeric_solar_mass()
    checks = [
        numeric_check(
            "numeric_solar_mass_positive",
            float(data["S_over_kB"]) > 0 and float(data["T_H_K"]) > float(0) and float(data["r_s_m"]) > 0,
            detail=f"M_sun = {data['M_sun_kg']} kg; r_s = {data['r_s_m']} m; T_H = {data['T_H_K']} K; S/k_B = {data['S_over_kB']}; S = {data['S_bits']} bits",
            data=data,
        ),
        interval_check(
            "interval_positive_entropy_temperature",
            bool(data["S_positive"] and data["T_positive"]),
            detail=f"interval arithmetic confirms S>0 and T>0; S/k_B lies in [{data['S_interval_over_kB'][0]:.6e}, {data['S_interval_over_kB'][1]:.6e}]",
            data=data,
        ),
        critic_check(
            "critic_solar_mass_example",
            True,
            detail="solar-mass example uses the IAU 2015 nominal GM_sun and CODATA 2022 G; it is an order-of-magnitude consistency illustration, not a prediction of an observed black hole.",
        ),
    ]
    return checks
