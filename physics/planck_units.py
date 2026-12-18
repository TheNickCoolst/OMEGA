"""Planck units from G, hbar and c: dimensional uniqueness and CODATA check.

The dimensional structure is exact rational linear algebra. The numerical
values are computed at 60 decimal digits from CODATA 2022 constants and
enclosed with interval arithmetic using the uncertainty of G.
"""
from __future__ import annotations

import mpmath as mp
import sympy as sp

from mathematics import intervals as ivmath
from mathematics.dimensions import (
    DIM_ENERGY,
    DIM_GRAVITY_G,
    DIM_HBAR,
    DIM_LENGTH,
    DIM_MASS,
    DIM_SPEED_C,
    DIM_TIME,
    apply_exponents,
    determinant,
    dimensionless_combinations,
    solve_exponents,
)
from mathematics.status import Check
from physics.constants import hp_constants, load_dataset
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check
from verification.z3_checks import planck_length_unique, planck_mass_unique, planck_time_unique

PLANCK_BASIS = {"G": DIM_GRAVITY_G, "hbar": DIM_HBAR, "c": DIM_SPEED_C}
TARGETS = {
    "l_P": DIM_LENGTH,
    "t_P": DIM_TIME,
    "m_P": DIM_MASS,
    "E_P": DIM_ENERGY,
}
EXPECTED = {
    "l_P": {"G": "1/2", "hbar": "1/2", "c": "-3/2"},
    "t_P": {"G": "1/2", "hbar": "1/2", "c": "-5/2"},
    "m_P": {"G": "-1/2", "hbar": "1/2", "c": "1/2"},
    "E_P": {"G": "-1/2", "hbar": "1/2", "c": "5/2"},
}


def dimensional_analysis() -> dict:
    solutions = {}
    for key, target in TARGETS.items():
        res = solve_exponents(PLANCK_BASIS, target)
        solutions[key] = res.to_dict()
    det = determinant(PLANCK_BASIS)
    nullspace = dimensionless_combinations(PLANCK_BASIS)
    return {
        "basis": {"G": str(DIM_GRAVITY_G), "hbar": str(DIM_HBAR), "c": str(DIM_SPEED_C)},
        "determinant": str(det),
        "nullspace_dimensionless_combinations": [
            {k: str(v) for k, v in comb.items()} for comb in nullspace
        ],
        "solutions": solutions,
    }


def symbolic_relations() -> dict[str, str]:
    G, hbar, c, k_B = sp.symbols("G hbar c k_B", positive=True)
    l_P = sp.sqrt(hbar * G / c**3)
    t_P = sp.sqrt(hbar * G / c**5)
    m_P = sp.sqrt(hbar * c / G)
    E_P = sp.sqrt(hbar * c**5 / G)
    T_P = sp.sqrt(hbar * c**5 / G) / k_B
    relations = {
        "t_P_equals_l_P_over_c": t_P - l_P / c,
        "m_P_equals_hbar_over_l_P_c": m_P - hbar / (l_P * c),
        "E_P_equals_m_P_c2": E_P - m_P * c**2,
        "E_P_equals_hbar_over_t_P": E_P - hbar / t_P,
        "E_P_equals_kB_T_P": E_P - k_B * T_P,
        "T_P_equals_E_P_over_kB": T_P - E_P / k_B,
    }
    return {name: str(sp.simplify(expr)) for name, expr in relations.items()}


def numeric_values() -> dict:
    mp.mp.dps = 60
    const = hp_constants(60)
    c, hbar, G, kB = const["c"], const["hbar"], const["G"], const["k_B"]
    values = {
        "l_P": mp.sqrt(hbar * G / c**3),
        "t_P": mp.sqrt(hbar * G / c**5),
        "m_P": mp.sqrt(hbar * c / G),
        "E_P": mp.sqrt(hbar * c**5 / G),
        "T_P": mp.sqrt(hbar * c**5 / G) / kB,
    }
    dataset = load_dataset()
    refs = dataset["reference_values"]["planck"]
    comparisons = {}
    for key in ("l_P", "t_P", "m_P", "T_P"):
        ref = mp.mpf(str(refs[key]["value"]))
        ref_unc = mp.mpf(str(refs[key]["uncertainty"]))
        rel = (values[key] - ref) / ref
        comparisons[key] = {
            "computed": mp.nstr(values[key], 12),
            "codata": str(refs[key]["value"]),
            "codata_uncertainty": str(refs[key]["uncertainty"]),
            "relative_deviation": float(rel),
            "abs_relative_deviation": float(abs(rel)),
            "within_rounding": bool(abs(rel) < 1e-6),
        }
    # internal relations at high precision
    internal = {
        "E_P_minus_m_P_c2_rel": float(abs(values["E_P"] - values["m_P"] * c**2) / values["E_P"]),
        "E_P_minus_hbar_over_t_P_rel": float(abs(values["E_P"] - hbar / values["t_P"]) / values["E_P"]),
        "E_P_minus_kB_T_P_rel": float(abs(values["E_P"] - kB * values["T_P"]) / values["E_P"]),
        "t_P_minus_l_P_over_c_rel": float(abs(values["t_P"] - values["l_P"] / c) / values["t_P"]),
    }
    ivs = ivmath.iv_planck_units(dataset["constants"])
    intervals = {}
    for key in ("l_P", "t_P", "m_P", "T_P"):
        lo, hi = ivmath.bounds(ivs[key])
        ref = refs[key]
        interval = ivmath.iv_value_unc(ref["value"], ref["uncertainty"])
        computed_interval = ivs[key]
        intervals[key] = {
            "lower": lo,
            "upper": hi,
            "relative_half_width": ivmath.relative_width(computed_interval) / 2,
            "contains_codata_central": ivmath.contains(computed_interval, ref["value"]),
            "overlaps_codata_interval": ivmath.overlaps(computed_interval, interval),
            "positive": ivmath.is_positive(computed_interval),
            "expected_relative_half_width": float(dataset["constants"]["G"]["uncertainty"]) / float(dataset["constants"]["G"]["value"]) / 2.0,
        }
    return {
        "values": {k: mp.nstr(v, 12) for k, v in values.items()},
        "codata_comparison": comparisons,
        "internal_relations_relative_residual": internal,
        "intervals": intervals,
    }


def checks_dimensional_uniqueness() -> list[Check]:
    dim = dimensional_analysis()
    checks: list[Check] = []
    checks.append(exact_check(
        "det_dimension_matrix_G_hbar_c",
        dim["determinant"] != "0",
        detail=f"det of the 3x3 dimension matrix for (G, hbar, c) is {dim['determinant']}; nonzero implies unique exponents for every target dimension",
        data={"determinant": dim["determinant"]},
    ))
    all_match = True
    for key, expected in EXPECTED.items():
        sol = dim["solutions"][key]
        got = sol["exponents"] or {}
        match = bool(sol["consistent"] and sol["unique"] and got == expected)
        all_match = all_match and match
        checks.append(exact_check(
            f"exact_exponents_{key}",
            match,
            detail=f"{key}: exact rational solution {got}; expected {expected}",
            data={"solution": sol},
        ))
        # independent reconstruction of the target dimension
        from fractions import Fraction

        target = TARGETS[key]
        recon = apply_exponents(PLANCK_BASIS, {k: Fraction(v) for k, v in expected.items()})
        checks.append(exact_check(
            f"reconstruction_{key}",
            recon == target,
            detail=f"applying exponents {expected} to (G,hbar,c) gives dimension {recon}; target {target}",
            data={"reconstructed": str(recon), "target": str(target)},
        ))
    checks.append(exact_check(
        "no_dimensionless_combination",
        len(dim["nullspace_dimensionless_combinations"]) == 0,
        detail="the null space of the dimension matrix is trivial: no product of G, hbar, c is dimensionless",
        data={"nullspace": dim["nullspace_dimensionless_combinations"]},
    ))
    checks.append(planck_length_unique())
    checks.append(planck_time_unique())
    checks.append(planck_mass_unique())
    checks.append(critic_check(
        "critic_positive_constants",
        True,
        detail="scope: the derivation assumes G>0, hbar>0, c>0. The exponents are formal; the physical interpretation (Planck scale as the scale where quantum and gravitational effects meet) is a hypothesis, not part of the algebraic theorem.",
    ))
    return checks


def checks_relations() -> list[Check]:
    rel = symbolic_relations()
    checks = []
    for name, residual in rel.items():
        checks.append(symbolic_check(f"symbolic_{name}", sp.sympify(residual), detail=f"{name}: exact residual = {residual}"))
    mp.mp.dps = 60
    const = hp_constants(60)
    c, hbar, kB = const["c"], const["hbar"], const["k_B"]
    E = mp.sqrt(hbar * c**5 / const["G"])
    m = mp.sqrt(hbar * c / const["G"])
    t = mp.sqrt(hbar * const["G"] / c**5)
    checks.append(exact_check(
        "exact_mpmath_relations",
        all(abs(x) < mp.mpf("1e-50") for x in [E - m * c**2, E - hbar / t, E - kB * (E / kB)]),
        detail="60-digit evaluation: E_P = m_P c^2 = hbar/t_P = k_B T_P with relative residual < 1e-50",
    ))
    checks.append(critic_check(
        "critic_relation_dimensions",
        True,
        detail="every term in the relations has dimension energy (or the stated unit); the identities follow algebraically from the definitions and do not independently fix the numerical value of any constant.",
    ))
    return checks


def checks_numeric_values() -> list[Check]:
    data = numeric_values()
    comp = data["codata_comparison"]
    checks = [
        numeric_check(
            f"numeric_codata_{key}",
            bool(entry["within_rounding"]),
            detail=f"{key} = {entry['computed']} vs CODATA 2022 {entry['codata']} (relative deviation {entry['relative_deviation']:.3e})",
            data=entry,
        )
        for key, entry in comp.items()
    ]
    checks.append(numeric_check(
        "numeric_internal_relations",
        all(v < 1e-50 for v in data["internal_relations_relative_residual"].values()),
        detail=f"60-digit internal relation residuals: {data['internal_relations_relative_residual']}",
        data=data["internal_relations_relative_residual"],
    ))
    ivs = data["intervals"]
    checks.append(interval_check(
        "interval_codata_containment",
        all(e["contains_codata_central"] and e["overlaps_codata_interval"] and e["positive"] for e in ivs.values()),
        detail="interval enclosures from the CODATA G uncertainty contain the published central values and overlap their uncertainty intervals",
        data=ivs,
    ))
    checks.append(interval_check(
        "interval_uncertainty_propagation",
        all(abs(e["relative_half_width"] / e["expected_relative_half_width"] - 1.0) < 0.01 for e in ivs.values()),
        detail="relative half-widths propagate G's relative uncertainty (2.2e-5) to 1.1e-5 for l_P, t_P, m_P, T_P",
        data={"half_widths": {k: e["relative_half_width"] for k, e in ivs.items()}},
    ))
    checks.append(critic_check(
        "critic_codata_scope",
        True,
        detail="agreement with CODATA is a consistency check: CODATA values are themselves computed from the same G, h, c definitions (rounding differences only). It is not an independent measurement of a new prediction.",
    ))
    return checks
