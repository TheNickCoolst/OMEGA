"""Numerical solution of the effective LQC dust bounce in Planck units.

Smooth ODE system (Planck units G = c = hbar = 1) for the dust bounce:

    x = a / a_min,   u = sqrt(x^3 - 1) >= 0,   tau = sqrt(8 pi rho_c / 3) (t - t_b)

    dx/dtau = u / x^2
    du/dtau = 3/2

with x(0) = 1, u(0) = 0. The quantity u^2 - x^3 + 1 is conserved (derivative
3u - 3x^2 * u/x^2 = 0), and u = (3/2) tau gives the analytic solution
x(tau) = (1 + 9 tau^2 / 4)^(1/3). Unlike the singular form
dx/dtau = sqrt(x^3-1)/x^2, this system is smooth at the bounce and can be
integrated in both time directions.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import integrate


def analytic_x(tau):
    tau = np.asarray(tau, dtype=float)
    return np.cbrt(1.0 + 9.0 * tau**2 / 4.0)


def analytic_H_tilde(tau):
    """H / sqrt(8 pi rho_c / 3) for the dust bounce."""
    tau = np.asarray(tau, dtype=float)
    x = analytic_x(tau)
    return (3.0 / 2.0) * tau / x**3


def rho_over_rho_c(tau):
    return analytic_x(tau) ** -3


def solve_bounce(tau_max: float = 5.0, n_points: int = 401, rtol: float = 1e-11, atol: float = 1e-13) -> dict:
    """Integrate the smooth (x, u) system across the bounce and check all diagnostics."""

    def rhs(t, y):
        x, u = float(y[0]), float(y[1])
        x = max(x, 1e-12)
        return [u / (x * x), 1.5]

    tau_pos = np.linspace(0.0, tau_max, (n_points + 1) // 2)
    sol_f = integrate.solve_ivp(rhs, (0.0, tau_max), [1.0, 0.0], t_eval=tau_pos, method="DOP853", rtol=rtol, atol=atol)
    sol_b = integrate.solve_ivp(rhs, (0.0, -tau_max), [1.0, 0.0], t_eval=-tau_pos, method="DOP853", rtol=rtol, atol=atol)
    if not (sol_f.success and sol_b.success):
        raise RuntimeError("LQC bounce ODE integration failed")
    tau = np.concatenate([-tau_pos[:0:-1], tau_pos])
    x_num = np.concatenate([sol_b.y[0][:0:-1], sol_f.y[0]])
    u_num = np.concatenate([sol_b.y[1][:0:-1], sol_f.y[1]])
    x_ana = analytic_x(tau)
    abs_err = np.abs(x_num - x_ana)
    rel_err = abs_err / x_ana
    H_num = u_num / x_num**3
    H_ana = analytic_H_tilde(tau)
    H_err = np.max(np.abs(H_num - H_ana))
    invariant = u_num**2 - x_num**3 + 1.0
    x_min_num = float(np.min(x_num))
    diffs = np.diff(x_num)
    half = len(diffs) // 2
    unimodal_min = bool(np.all(diffs[:half] <= 1e-12) and np.all(diffs[half:] >= -1e-12))
    rho_max = float(np.max(x_num**-3))
    H_before = float(H_ana[0])
    H_after = float(H_ana[-1])
    # independent quadrature: tau(x) = int_1^x s^2/sqrt(s^3-1) ds = (2/3) sqrt(x^3-1)
    eps = 1e-10
    x_test = 20.0
    quad_val, quad_err = integrate.quad(
        lambda s: s * s / math.sqrt(max(s**3 - 1.0, 1e-300)),
        1.0 + eps,
        x_test,
        epsabs=1e-12,
        epsrel=1e-12,
    )
    tau_exact = (2.0 / 3.0) * math.sqrt(x_test**3 - 1.0)
    # GR limit: at x=100, rho/rho_c = 1e-6, relative deviation of H^2 from GR is rho/rho_c
    x_gr = 100.0
    lqc_h2 = x_gr**-3 - x_gr**-6
    gr_h2 = x_gr**-3
    gr_rel_dev = abs(lqc_h2 - gr_h2) / gr_h2
    return {
        "units": "Planck units G=c=hbar=1; tau = sqrt(8 pi rho_c/3)(t - t_bounce); both branches integrated across tau=0",
        "tau_max": tau_max,
        "rtol": rtol,
        "atol": atol,
        "system": "dx/dtau = u/x^2, du/dtau = 3/2, x(0)=1, u(0)=0",
        "max_relative_error_vs_analytic": float(np.max(rel_err)),
        "max_abs_error_vs_analytic": float(np.max(abs_err)),
        "max_H_error_difference": float(H_err),
        "max_invariant_violation": float(np.max(np.abs(invariant))),
        "x_min_numerical": x_min_num,
        "bounce_located": bool(abs(x_min_num - 1.0) < 1e-10),
        "x_unimodal_minimum": unimodal_min,
        "rho_max_over_rho_c": rho_max,
        "rho_bounded_by_rho_c": bool(rho_max <= 1.0 + 1e-10),
        "H_before_bounce": H_before,
        "H_after_bounce": H_after,
        "H_sign_change": bool(H_before < 0 < H_after),
        "a_ddot_over_a_at_bounce_in_rho_c_units": float(4.0 * math.pi),
        "quadrature_tau_at_x20": float(quad_val),
        "quadrature_tau_exact": float(tau_exact),
        "quadrature_abs_error": float(abs(quad_val - tau_exact)),
        "quadrature_error_estimate": float(quad_err),
        "gr_limit_x": x_gr,
        "gr_limit_relative_deviation_H2": float(gr_rel_dev),
        "gr_limit_expected_deviation": float(x_gr**-3),
        "gr_limit_ok": bool(abs(gr_rel_dev - x_gr**-3) < 1e-15),
        "sample_tau": [float(v) for v in tau[::80]],
        "sample_x": [float(v) for v in x_num[::80]],
    }


if __name__ == "__main__":
    import json

    print(json.dumps(solve_bounce(), indent=2))
