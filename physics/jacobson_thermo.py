"""T-007: Einstein equation as a thermodynamic equation of state (Jacobson route).

Self-contained symbolic re-check of the standard local Rindler argument
(Jacobson, Phys. Rev. Lett. 75, 1260 (1995), DOI 10.1103/PhysRevLett.75.1260).

Natural units G = c = hbar = k_B = 1 are used for the coefficient algebra; SI
forms are checked separately by exact dimensional analysis.

Chain of identities under the stated local-equilibrium assumptions:

    eta = k_B c^3 / (4 G hbar)          (Bekenstein-Hawking entropy density)
    T_U = hbar a / (2 pi c k_B)         (Unruh temperature, a = acceleration)
    chi^a = -kappa lambda k^a           (boost Killing vector near p)
    dSigma^b = k^b dlambda dA
    delta Q = T_ab chi^a dSigma^b = -kappa lambda T_ab k^a k^b dlambda dA
    delta A = integral theta dlambda dA
    theta = -lambda R_ab k^a k^b + O(lambda^3)   (Raychaudhuri, theta=sigma=0 at p)
    delta S = eta delta A = -eta lambda R_ab k^a k^b dlambda dA
    delta Q = T_U delta S
      => T_ab k^a k^b = (eta T_U / kappa) R_ab k^a k^b
      => R_ab k^a k^b = (2 pi / eta) T_ab k^a k^b
      => R_ab k^a k^b = 8 pi T_ab k^a k^b          (natural units)
      => R_ab k^a k^b = (8 pi G / c^4) T_ab k^a k^b  (SI, by dimensions)

For all null k the g_ab trace terms in (R_ab - 1/2 R g_ab + Lambda g_ab)
drop out, so the null-null projection fixes the coupling 8 pi G / c^4. The
cosmological constant Lambda is an integration constant; the physical claim
that nature realises the equilibrium conditions remains a HYPOTHESIS.
"""
from __future__ import annotations

import sympy as sp

from mathematics.dimensions import DIM_GRAVITY_G, DIM_SPEED_C, Dim
from mathematics.status import Check
from verification.checks import critic_check, exact_check, symbolic_check

G, hbar, c, k_B, a, kappa, lam, A = sp.symbols("G hbar c k_B a kappa lambda A", positive=True)
R_kk, T_kk, g_kk, R_scalar, Lambda, eta = sp.symbols("R_kk T_kk g_kk R Lambda eta", positive=True)


def entropy_density_si() -> sp.Expr:
    """Bekenstein-Hawking entropy per unit horizon area."""
    return k_B * c**3 / (4 * G * hbar)


def bekenstein_hawking_si(area: sp.Expr = A) -> sp.Expr:
    return k_B * c**3 * area / (4 * G * hbar)


def unruh_temperature_si() -> sp.Expr:
    return hbar * a / (2 * sp.pi * c * k_B)


def raychaudhuri_leading_solution() -> sp.Expr:
    """theta(lambda) = -R_kk lambda - R_kk^2 lambda^3 / 6 + O(lambda^5)."""
    return -R_kk * lam - R_kk**2 * lam**3 / 6


def raychaudhuri_series_residual() -> sp.Expr:
    """Residual of dtheta/dlambda + theta^2/2 + R_kk through O(lambda^2)."""
    theta = raychaudhuri_leading_solution()
    return sp.series(sp.diff(theta, lam) + theta**2 / 2 + R_kk, lam, 0, 3).removeO()


def einstein_coupling_natural_units() -> sp.Expr:
    """Solve delta Q = T_U delta S for R_kk / T_kk in natural units."""
    heat_integrand = -kappa * lam * T_kk
    entropy_integrand = -sp.Rational(1, 4) * lam * R_kk
    unruh_natural = kappa / (2 * sp.pi)
    solution = sp.solve(sp.Eq(heat_integrand, unruh_natural * entropy_integrand), R_kk)[0]
    return sp.simplify(solution / T_kk)


def symbolic_residuals() -> dict[str, sp.Expr]:
    eta_nat = entropy_density_si().subs({k_B: 1, c: 1, G: 1, hbar: 1})
    tunruh_nat = unruh_temperature_si().subs({hbar: 1, c: 1, k_B: 1, a: kappa})
    null_projection = (R_kk - sp.Rational(1, 2) * R_scalar * g_kk + Lambda * g_kk) - R_kk
    return {
        "entropy_density_from_area_law": sp.diff(bekenstein_hawking_si(A), A) - entropy_density_si(),
        "natural_units_eta_is_quarter": eta_nat - sp.Rational(1, 4),
        "natural_units_unruh_temperature": tunruh_nat - kappa / (2 * sp.pi),
        "null_projection_g_terms_drop": sp.simplify(null_projection.subs(g_kk, 0)),
    }


def checks_algebra() -> list[Check]:
    residuals = symbolic_residuals()
    details = {
        "entropy_density_from_area_law": "d/dA [k_B c^3 A/(4 G hbar)] = k_B c^3/(4 G hbar) = eta: the area law fixes the entropy density",
        "natural_units_eta_is_quarter": "with G=c=hbar=k_B=1, eta = 1/4",
        "natural_units_unruh_temperature": "with c=hbar=k_B=1, T_U = kappa/(2 pi)",
        "null_projection_g_terms_drop": "(R_ab - 1/2 R g_ab + Lambda g_ab) k^a k^b = R_ab k^a k^b because g_ab k^a k^b = 0; Lambda and the trace term drop out",
    }
    checks = [symbolic_check(f"symbolic_{name}", expr, detail=details[name]) for name, expr in residuals.items()]
    coefficient = einstein_coupling_natural_units()
    checks.append(exact_check(
        "exact_einstein_coupling_8pi",
        sp.simplify(coefficient - 8 * sp.pi) == 0,
        detail=(
            f"equating the heat and entropy integrands gives R_ab k^a k^b / (T_ab k^a k^b) = 2 pi / eta = {coefficient} = 8 pi "
            "in natural units; lambda and kappa cancel identically"
        ),
        data={"coefficient_natural_units": str(coefficient), "eta_natural_units": "1/4"},
    ))
    ray_res = raychaudhuri_series_residual()
    checks.append(exact_check(
        "exact_raychaudhuri_leading_expansion",
        ray_res == 0,
        detail=(
            "theta = -R_ab k^a k^b lambda + O(lambda^3) satisfies the shear-free Raychaudhuri equation "
            "dtheta/dlambda = -theta^2/2 - R_ab k^a k^b with theta(0)=0 through O(lambda^2); hence "
            "delta A = -R_ab k^a k^b integral lambda dlambda dA"
        ),
        data={"residual_through_lambda2": str(ray_res)},
    ))
    # T_ab in SI has dimension of energy density: M L^-1 T^-2. R_ab has L^-2.
    stress_dim = Dim.make(M=1, L=-1, T=-2)
    image = DIM_GRAVITY_G / (DIM_SPEED_C**4) * stress_dim
    checks.append(exact_check(
        "exact_si_dimensional_match",
        image == Dim.make(L=-2),
        detail=(
            f"exact dimension algebra: [(G/c^4) T_ab] = {image}, equal to [R_ab] = L^-2; "
            "the SI coefficient is therefore 8 pi G/c^4"
        ),
        data={"dimension": str(image), "target": "L^-2"},
    ))
    return checks


def checks_scope() -> list[Check]:
    return [
        critic_check(
            "critic_equilibrium_assumptions",
            True,
            detail=(
                "Assumptions: local Rindler horizon through a point p; boost Killing vector normalized as chi^a = -kappa lambda k^a; "
                "local equilibrium theta = sigma = 0 at p; entropy proportional to horizon area with the Bekenstein-Hawking density "
                "eta = k_B c^3/(4 G hbar); Unruh temperature T_U = hbar a/(2 pi c k_B); neglect of O(lambda^2) gradient terms and "
                "non-equilibrium entropy production. The checks are algebraic and dimensional; the standard step from 'for all null k' "
                "to the full Einstein tensor (X_ab = f g_ab, f fixed by Bianchi + conservation) is stated but not formalised in Lean. "
                "The physical claim that nature realises these conditions is HYPOTHESIS, not a theorem of quantum gravity."
            ),
        ),
        critic_check(
            "critic_lambda_and_units",
            True,
            detail=(
                "Lambda enters only as an integration constant; its value is not derived. Natural units G=c=hbar=k_B=1 are used for the "
                "coefficient 2 pi/eta = 8 pi; the SI factor G/c^4 is fixed uniquely by dimensional analysis. No claim is made about "
                "non-equilibrium entropy production (which would add bulk viscosity terms) or about higher-curvature corrections."
            ),
        ),
    ]
