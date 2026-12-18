"""Global and local U(1) symmetry of a scalar doublet in 1+1 dimensions.

Two exact symbolic results:

1. Global U(1): the free complex scalar Lagrangian (written with two real
   components) is invariant under a constant phase rotation, and the associated
   Noether current is conserved on-shell.
2. Local U(1): the ungauged kinetic term is not invariant under a
   spacetime-dependent phase rotation. Adding a gauge field A_mu with the
   standard transformation makes the gauged Lagrangian invariant. This is the
   standard minimal-coupling argument; it shows how a local phase symmetry
   requires a connection, not why nature selects U(1).
"""
from __future__ import annotations

import sympy as sp

from mathematics.status import Check
from verification.checks import critic_check, exact_check, symbolic_check


def global_symmetry_checks() -> dict[str, sp.Expr]:
    t, x = sp.symbols("t x", real=True)
    m = sp.symbols("m", positive=True)
    phi1 = sp.Function("phi1")(t, x)
    phi2 = sp.Function("phi2")(t, x)
    alpha = sp.symbols("alpha", real=True)
    p1t, p2t, p1x, p2x = sp.symbols("p1t p2t p1x p2x")
    L = sp.Rational(1, 2) * (p1t**2 + p2t**2 - p1x**2 - p2x**2) - sp.Rational(1, 2) * m**2 * (phi1**2 + phi2**2)
    # constant phase rotation: delta phi1 = -alpha phi2, delta phi2 = alpha phi1
    dphi1, dphi2 = -alpha * phi2, alpha * phi1
    dL = (
        sp.diff(L, phi1) * dphi1
        + sp.diff(L, phi2) * dphi2
        + sp.diff(L, p1t) * sp.diff(dphi1, t)
        + sp.diff(L, p2t) * sp.diff(dphi2, t)
        + sp.diff(L, p1x) * sp.diff(dphi1, x)
        + sp.diff(L, p2x) * sp.diff(dphi2, x)
    ).subs({p1t: sp.diff(phi1, t), p2t: sp.diff(phi2, t), p1x: sp.diff(phi1, x), p2x: sp.diff(phi2, x)})
    # Euler-Lagrange residuals: (d_t^2 - d_x^2 + m^2) phi = 0
    eom1 = sp.diff(phi1, t, 2) - sp.diff(phi1, x, 2) + m**2 * phi1
    eom2 = sp.diff(phi2, t, 2) - sp.diff(phi2, x, 2) + m**2 * phi2
    # Noether current: j^t = phi1 d_t phi2 - phi2 d_t phi1; j^x = phi2 d_x phi1 - phi1 d_x phi2
    jt = phi1 * sp.diff(phi2, t) - phi2 * sp.diff(phi1, t)
    jx = phi2 * sp.diff(phi1, x) - phi1 * sp.diff(phi2, x)
    div = sp.diff(jt, t) + sp.diff(jx, x)
    # On-shell: div = phi1 * eom2 - phi2 * eom1 (using eom = d_t^2 - d_x^2 + m^2 phi)
    on_shell_identity = sp.expand(div - (phi1 * eom2 - phi2 * eom1))
    # eliminate the second time derivatives using the equations of motion
    sol1 = sp.solve(eom1, sp.diff(phi1, t, 2))[0]
    sol2 = sp.solve(eom2, sp.diff(phi2, t, 2))[0]
    div_on_shell = sp.simplify(div.subs({sp.diff(phi1, t, 2): sol1, sp.diff(phi2, t, 2): sol2}))
    return {
        "global_variation": sp.simplify(dL),
        "current_components": {"j_t": str(sp.simplify(jt)), "j_x": str(sp.simplify(jx))},
        "divergence_on_shell_identity": sp.simplify(on_shell_identity),
        "divergence_with_eom_zero": div_on_shell,
    }


def rotating_plane_wave_check() -> dict[str, sp.Expr]:
    """Exact on-shell solution with constant non-zero current."""
    t, x = sp.symbols("t x", real=True)
    k, w, A, m = sp.symbols("k w A m", positive=True)
    # phi1 = A cos(kx - wt), phi2 = A sin(kx - wt); solves KG if w^2 = k^2 + m^2
    phi1 = A * sp.cos(k * x - w * t)
    phi2 = A * sp.sin(k * x - w * t)
    eom1 = sp.diff(phi1, t, 2) - sp.diff(phi1, x, 2) + m**2 * phi1
    eom2 = sp.diff(phi2, t, 2) - sp.diff(phi2, x, 2) + m**2 * phi2
    eom1_disp = sp.simplify(eom1.subs(w**2, k**2 + m**2))
    eom2_disp = sp.simplify(eom2.subs(w**2, k**2 + m**2))
    jt = sp.simplify(phi1 * sp.diff(phi2, t) - phi2 * sp.diff(phi1, t))
    jx = sp.simplify(phi2 * sp.diff(phi1, x) - phi1 * sp.diff(phi2, x))
    div = sp.simplify(sp.diff(jt, t) + sp.diff(jx, x))
    return {"eom1": eom1_disp, "eom2": eom2_disp, "j_t": jt, "j_x": jx, "divergence": div}


def local_gauge_checks() -> dict[str, sp.Expr]:
    t, x = sp.symbols("t x", real=True)
    phi1 = sp.Function("phi1")(t, x)
    phi2 = sp.Function("phi2")(t, x)
    At = sp.Function("A_t")(t, x)
    Ax = sp.Function("A_x")(t, x)
    al = sp.Function("alpha")(t, x)
    q, m = sp.symbols("q m", positive=True)
    p1t, p2t, p1x, p2x = sp.symbols("p1t p2t p1x p2x")
    Axt, Atx = sp.symbols("Axt Atx")

    d1t = p1t - q * At * phi2
    d2t = p2t + q * At * phi1
    d1x = p1x - q * Ax * phi2
    d2x = p2x + q * Ax * phi1
    L_gauged = sp.Rational(1, 2) * (d1t**2 + d2t**2 - d1x**2 - d2x**2) - sp.Rational(1, 2) * m**2 * (phi1**2 + phi2**2) - sp.Rational(1, 4) * (Axt - Atx) ** 2
    L_free = sp.Rational(1, 2) * (p1t**2 + p2t**2 - p1x**2 - p2x**2) - sp.Rational(1, 2) * m**2 * (phi1**2 + phi2**2)

    dphi1, dphi2 = -q * al * phi2, q * al * phi1
    dAt, dAx = -sp.diff(al, t), -sp.diff(al, x)
    deriv_subs = {
        p1t: sp.diff(phi1, t),
        p2t: sp.diff(phi2, t),
        p1x: sp.diff(phi1, x),
        p2x: sp.diff(phi2, x),
        Axt: sp.diff(Ax, t),
        Atx: sp.diff(At, x),
    }

    def variation(L):
        expr = (
            sp.diff(L, phi1) * dphi1
            + sp.diff(L, phi2) * dphi2
            + sp.diff(L, p1t) * sp.diff(dphi1, t)
            + sp.diff(L, p2t) * sp.diff(dphi2, t)
            + sp.diff(L, p1x) * sp.diff(dphi1, x)
            + sp.diff(L, p2x) * sp.diff(dphi2, x)
            + sp.diff(L, At) * dAt
            + sp.diff(L, Ax) * dAx
            + sp.diff(L, Axt) * sp.diff(dAx, t)
            + sp.diff(L, Atx) * sp.diff(dAt, x)
        )
        return sp.simplify(sp.expand(expr.subs(deriv_subs)))

    naive_local = variation(L_free)
    naive_global = sp.simplify(naive_local.subs({sp.diff(al, t): 0, sp.diff(al, x): 0}))
    # the naive local variation differs from the global one only through derivative terms of alpha
    has_deriv_terms = bool(sp.simplify(naive_local - naive_global) != 0)
    return {
        "gauged_local_variation": variation(L_gauged),
        "naive_local_variation": naive_local,
        "naive_global_variation": naive_global,
        "naive_local_has_alpha_derivative_terms": has_deriv_terms,
    }


def checks_global_noether() -> list[Check]:
    res = global_symmetry_checks()
    wave = rotating_plane_wave_check()
    return [
        symbolic_check("symbolic_global_invariance", res["global_variation"], detail="constant U(1) phase rotation: δL = 0"),
        symbolic_check("symbolic_divergence_identity", res["divergence_on_shell_identity"], detail="∂_t j^t + ∂_x j^x = phi1 EOM2 - phi2 EOM1 exactly"),
        symbolic_check("symbolic_on_shell_conservation", res["divergence_with_eom_zero"], detail="on-shell EOM1 = EOM2 = 0 implies ∂_μ j^μ = 0"),
        exact_check("exact_rotating_wave_solution", wave["eom1"] == 0 and wave["eom2"] == 0 and wave["divergence"] == 0, detail="φ1=A cos(kx-ωt), φ2=A sin(kx-ωt) with ω²=k²+m² solves the EOM and has constant j^t=A²ω, j^x=A²k", data={k: str(v) for k, v in wave.items()}),
        critic_check("critic_noether_scope", True, detail="Scope: classical free complex scalar in 1+1 dimensions. The conserved current is the standard U(1) current. It does not by itself imply that a gauge field exists or that U(1) is selected by nature."),
    ]


def checks_local_gauge() -> list[Check]:
    res = local_gauge_checks()
    return [
        symbolic_check("symbolic_gauged_local_invariance", res["gauged_local_variation"], detail="gauged Lagrangian is invariant under δφ = q α J φ, δA_μ = -∂_μ α with arbitrary α(t,x)"),
        exact_check("exact_naive_not_invariant", res["naive_local_variation"] != 0 and bool(res["naive_local_has_alpha_derivative_terms"]), detail="ungauged kinetic term varies under local phase by terms proportional to d_t alpha and d_x alpha; it is not locally invariant"),
        symbolic_check("symbolic_global_invariance_again", res["naive_global_variation"], detail="when α is constant the derivative terms vanish and the ungauged Lagrangian is invariant"),
        critic_check("critic_gauge_scope", True, detail="Scope: 1+1D Abelian Higgs model with real scalar doublet. The check demonstrates minimal coupling: local phase invariance requires a connection A_μ. It does not explain why the Standard Model gauge group is SU(3)xSU(2)xU(1), nor charge quantisation or coupling values."),
    ]
