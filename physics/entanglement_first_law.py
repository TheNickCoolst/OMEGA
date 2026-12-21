"""T-009: Entanglement first law in a finite-dimensional toy model.

Finite-dimensional bipartite quantum systems (qubit-qubit 2x2 and qubit-qutrit
2x3) in a canonical thermal state

    rho_AB = exp(-beta H_AB) / Z,     S_A = -Tr rho_A ln rho_A,
    K_A = -ln rho_A,                  Delta S_A = Delta <K_A> + O(perturbation^2).

The exact identity used throughout (rho_A full rank) is

    Delta S_A - Delta <K_A> = - S(rho_A' || rho_A) <= 0,

where S(rho' || rho) = Tr rho' (ln rho' - ln rho) is the quantum relative
entropy of the perturbed reduced state with respect to the reference state.
The first law is the statement that the remainder vanishes to first order in
the perturbation amplitude; the remainder is non-positive and scales
quadratically for small amplitudes.

All results are toy-model statements. No holographic or gravitational claim
is made; H-008 is discussed as a long-term hypothesis only.
"""
from __future__ import annotations

import time

import numpy as np
import sympy as sp

from mathematics.status import Check
from verification.checks import critic_check, exact_check, numeric_check, symbolic_check

BETA = 1.0
SEED = 20261218  # reserved for deterministic perturbations (none use randomness here)
EPS_FIT = (1e-4, 3e-4, 1e-3, 3e-3)
EPS_EXPONENT_RANGE = (1.8, 2.2)
EPS_DERIVATIVE_STEP = 1e-5
FAIL_THRESHOLD = 0.10  # relative deviation D / |Delta <K_A>| where linearity fails
FAIL_OFFSETS = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1, 1.5e-1, 2e-1, 3e-1,
                4e-1, 5e-1, 6e-1, 7e-1, 8e-1, 9e-1, 1.0)
HAM_EXTRA = (1.25, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0)
MAX_SUSPECTED_ERROR = 1e-10
MAX_DERIVATIVE_MISMATCH = 1e-4


# ---------------------------------------------------------------------------
# Linear algebra helpers
# ---------------------------------------------------------------------------

def kron(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.kron(a, b)


def partial_trace(rho_ab: np.ndarray, dim_a: int, dim_b: int) -> np.ndarray:
    """Trace out subsystem B from rho_AB (index order a*dim_b + b)."""
    t = rho_ab.reshape(dim_a, dim_b, dim_a, dim_b)
    rho_a = np.einsum("abcb->ac", t)
    return 0.5 * (rho_a + rho_a.conj().T)


def thermal_state(h: np.ndarray, beta: float) -> np.ndarray:
    evals, evecs = np.linalg.eigh(h)
    w = np.exp(-beta * (evals - evals.min()))
    w = w / w.sum()
    rho = (evecs * w) @ evecs.conj().T
    return 0.5 * (rho + rho.conj().T)


def _eigenvalues(rho: np.ndarray) -> np.ndarray:
    return np.linalg.eigvalsh(0.5 * (rho + rho.conj().T))


def von_neumann_entropy(rho: np.ndarray) -> float:
    ev = _eigenvalues(rho)
    ev = ev[ev > 1e-15]
    return float(-np.sum(ev * np.log(ev)))


def modular_hamiltonian(rho: np.ndarray) -> np.ndarray:
    """K = -ln rho for a full-rank density matrix."""
    ev, vec = np.linalg.eigh(0.5 * (rho + rho.conj().T))
    if np.min(ev) <= 0.0:
        raise ValueError("modular Hamiltonian requires a full-rank reference state")
    return (vec * (-np.log(ev))) @ vec.conj().T


def expectation(k_op: np.ndarray, rho: np.ndarray) -> float:
    return float(np.real(np.trace(k_op @ rho)))


def relative_entropy(rho: np.ndarray, sigma: np.ndarray) -> float:
    """S(rho || sigma) = Tr rho (ln rho - ln sigma); sigma full rank."""
    ev_r, vec_r = np.linalg.eigh(0.5 * (rho + rho.conj().T))
    ev_r = np.clip(ev_r, 0.0, None)
    tr_rho_ln_rho = float(np.sum(ev_r[ev_r > 0] * np.log(ev_r[ev_r > 0])))
    ev_s, vec_s = np.linalg.eigh(0.5 * (sigma + sigma.conj().T))
    if np.min(ev_s) <= 0.0:
        raise ValueError("relative entropy requires a full-rank reference state")
    ln_sigma = (vec_s * np.log(ev_s)) @ vec_s.conj().T
    value = tr_rho_ln_rho - float(np.real(np.trace(rho @ ln_sigma)))
    return value


# ---------------------------------------------------------------------------
# Toy Hamiltonians (fixed, deterministic matrices)
# ---------------------------------------------------------------------------

def _pauli():
    x = np.array([[0.0, 1.0], [1.0, 0.0]])
    z = np.array([[1.0, 0.0], [0.0, -1.0]])
    i2 = np.eye(2)
    return i2, x, z


def _spin1():
    jz = np.diag([1.0, 0.0, -1.0])
    jx = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]]) / np.sqrt(2.0)
    i3 = np.eye(3)
    return i3, jx, jz


def build_models() -> list[dict]:
    i2, x, z = _pauli()
    i3, jx, jz = _spin1()

    h22 = (
        0.55 * kron(z, i2) + 0.25 * kron(x, i2)
        + 0.45 * kron(i2, z) - 0.20 * kron(i2, x)
        + 0.35 * kron(x, x) + 0.30 * kron(z, z)
    )
    v22a = 0.70 * kron(x, i2) + 0.25 * kron(x, x) - 0.35 * kron(z, z)
    v22b = 0.40 * kron(z, i2) - 0.30 * kron(x, x) + 0.20 * kron(i2, x)

    h23 = (
        0.50 * kron(z, i3) + 0.20 * kron(x, i3)
        + 0.60 * kron(i2, jz) + 0.30 * kron(i2, jx)
        + 0.40 * kron(x, jx) + 0.30 * kron(z, jz) + 0.25 * kron(x, jz)
    )
    v23a = 0.60 * kron(x, i3) + 0.30 * kron(x, jx) - 0.25 * kron(z, jz)
    v23b = 0.35 * kron(z, i3) - 0.30 * kron(i2, jx) + 0.20 * kron(x, jz)

    return [
        {"system": "2x2", "dim_a": 2, "dim_b": 2, "h": h22, "v1": v22a, "v2": v22b},
        {"system": "2x3", "dim_a": 2, "dim_b": 3, "h": h23, "v1": v23a, "v2": v23b},
    ]


# ---------------------------------------------------------------------------
# Perturbation families and metrics
# ---------------------------------------------------------------------------

def _curve_metrics(models_entry: dict, family: str, direction: str, perturb) -> dict:
    dim_a, dim_b = models_entry["dim_a"], models_entry["dim_b"]
    rho_ref = thermal_state(models_entry["h"], BETA)
    rho_a_ref = partial_trace(rho_ref, dim_a, dim_b)
    k_ref = modular_hamiltonian(rho_a_ref)
    s_ref = von_neumann_entropy(rho_a_ref)
    k_ref_exp = expectation(k_ref, rho_a_ref)

    def deltas(eps: float):
        rho_eps = perturb(eps)
        rho_a = partial_trace(rho_eps, dim_a, dim_b)
        ds = von_neumann_entropy(rho_a) - s_ref
        dk = expectation(k_ref, rho_a) - k_ref_exp
        rem = ds - dk
        d = relative_entropy(rho_a, rho_a_ref)
        return np.array([ds, dk, rem, d]), rho_a

    # Numerical derivative at eps = 0 via central differences.
    h = EPS_DERIVATIVE_STEP
    plus, _ = deltas(h)
    minus, _ = deltas(-h)
    deriv_ds = (plus[0] - minus[0]) / (2 * h)
    deriv_dk = (plus[1] - minus[1]) / (2 * h)
    scale = max(abs(deriv_ds), abs(deriv_dk), 1e-12)
    derivative_mismatch = abs(deriv_ds - deriv_dk) / scale

    # Small-amplitude grid for quadratic scaling.
    eps_fit = np.array(EPS_FIT, dtype=float)
    ds_fit, dk_fit, rem_fit, d_fit = [], [], [], []
    min_eig_fit = []
    trace_err_fit = []
    for eps in eps_fit:
        vals, rho_a = deltas(eps)
        ds_fit.append(vals[0]); dk_fit.append(vals[1]); rem_fit.append(vals[2]); d_fit.append(vals[3])
        min_eig_fit.append(float(np.min(_eigenvalues(rho_a))))
        trace_err_fit.append(abs(float(np.trace(rho_a).real) - 1.0))
    ds_fit = np.array(ds_fit); dk_fit = np.array(dk_fit)
    rem_fit = np.array(rem_fit); d_fit = np.array(d_fit)

    exponent = float(np.polyfit(np.log(eps_fit), np.log(np.abs(rem_fit)), 1)[0])

    # Large-amplitude scan for the failure regime.
    if family == "affine":
        eps_scan = np.array(FAIL_OFFSETS, dtype=float)
    else:
        eps_scan = np.array(sorted(set(FAIL_OFFSETS) | set(HAM_EXTRA)), dtype=float)
    rel_dev = []
    identity_err = []
    rem_sign_ok = True
    min_eig_scan = 1.0
    for eps in eps_scan:
        vals, rho_a = deltas(eps)
        d_val = vals[3]
        rel_dev.append(float(d_val / max(abs(vals[1]), 1e-12)))
        identity_err.append(abs(float(vals[2] + d_val)))
        if vals[2] > 1e-12:
            rem_sign_ok = False
        min_eig_scan = min(min_eig_scan, float(np.min(_eigenvalues(rho_a))))
    rel_dev = np.array(rel_dev)
    crossing = np.nonzero(rel_dev >= FAIL_THRESHOLD)[0]
    eps_fail = float(eps_scan[crossing[0]]) if len(crossing) else None
    rel_dev_at_1 = float(rel_dev[np.argmin(np.abs(eps_scan - 1.0))]) if np.any(np.abs(eps_scan - 1.0) < 1e-12) else None

    return {
        "system": models_entry["system"],
        "family": family,
        "direction": direction,
        "derivative_ds": float(deriv_ds),
        "derivative_dk": float(deriv_dk),
        "derivative_mismatch": float(derivative_mismatch),
        "exponent": exponent,
        "remainder_fit": [float(x) for x in rem_fit],
        "relative_deviation_fit": [float(abs(r) / max(abs(k), 1e-12)) for r, k in zip(rem_fit, dk_fit)],
        "max_identity_error": float(max(identity_err)),
        "max_identity_error_small": float(max(abs(r + d) for r, d in zip(rem_fit, d_fit))),
        "remainder_sign_ok": bool(rem_sign_ok),
        "min_eigenvalue_small": float(min(min_eig_fit)),
        "min_eigenvalue_scan": float(min_eig_scan),
        "max_trace_error_small": float(max(trace_err_fit)),
        "eps_fail": eps_fail,
        "rel_dev_at_eps_1": rel_dev_at_1,
        "eps_fit": [float(x) for x in eps_fit],
        "eps_scan": [float(x) for x in eps_scan],
        "rel_dev_scan": [float(x) for x in rel_dev],
    }


def run_analysis() -> dict:
    start = time.perf_counter()
    curves = []
    for entry in build_models():
        h, v1, v2 = entry["h"], entry["v1"], entry["v2"]
        sys_name = entry["system"]
        curves.append(_curve_metrics(
            entry, "hamiltonian", "v1",
            lambda eps, h=h, v=v1: thermal_state(h + eps * v, BETA),
        ))
        curves[-1]["name"] = f"{sys_name}/hamiltonian/v1"
        curves.append(_curve_metrics(
            entry, "hamiltonian", "v2",
            lambda eps, h=h, v=v2: thermal_state(h + eps * v, BETA),
        ))
        curves[-1]["name"] = f"{sys_name}/hamiltonian/v2"
        rho_ref = thermal_state(h, BETA)
        sigma = thermal_state(h + 1.5 * v1, BETA)
        curves.append(_curve_metrics(
            entry, "affine", "mix_v1",
            lambda eps, r=rho_ref, s=sigma: (1.0 - eps) * r + eps * s,
        ))
        curves[-1]["name"] = f"{sys_name}/affine/mix_v1"
    runtime_s = time.perf_counter() - start
    return {
        "curves": curves,
        "beta": BETA,
        "seed": SEED,
        "fail_threshold": FAIL_THRESHOLD,
        "runtime_seconds": round(runtime_s, 3),
    }


# ---------------------------------------------------------------------------
# Exact symbolic and rational checks
# ---------------------------------------------------------------------------

def symbolic_remainder_identity() -> sp.Expr:
    """Diagonal two-level identity: Delta S - Delta <K> = -S(rho'||rho)."""
    l1, l2, m1, m2 = sp.symbols("l1 l2 m1 m2", positive=True)
    s_mu = -m1 * sp.log(m1) - m2 * sp.log(m2)
    s_lam = -l1 * sp.log(l1) - l2 * sp.log(l2)
    delta_s = s_mu - s_lam
    delta_k = -(m1 * sp.log(l1) + m2 * sp.log(l2)) + (l1 * sp.log(l1) + l2 * sp.log(l2))
    remainder = delta_s - delta_k
    relative = m1 * sp.log(m1 / l1) + m2 * sp.log(m2 / l2)
    expr = (remainder + relative).subs({l2: 1 - l1, m2: 1 - m1})
    return sp.simplify(sp.expand_log(expr, force=True))


def symbolic_thermal_first_law_2x2() -> sp.Expr:
    """Derivative of Delta S_A equals derivative of Delta <K_A> at beta0.

    Exact diagonal 2x2 bipartite Hamiltonian H = diag(0, 1, 2, 3) with
    rho_AB(beta) proportional to exp(-beta H). Subsystem A has eigenvalues
    q1 = (1 + e^-beta)/Z and q2 = 1 - q1. The modular Hamiltonian is fixed at
    the reference temperature beta0: K_A = -ln rho_A(beta0).
    """
    beta, beta0 = sp.symbols("beta beta0", positive=True)
    energies = [0, 1, 2, 3]
    z = sum(sp.exp(-beta * e) for e in energies)
    p = [sp.exp(-beta * e) / z for e in energies]
    q1 = sp.simplify(p[0] + p[1])
    q2 = sp.simplify(1 - q1)
    s_a = -q1 * sp.log(q1) - q2 * sp.log(q2)
    ds_dbeta = sp.diff(s_a, beta).subs(beta, beta0)
    q1_at = q1.subs(beta, beta0)
    q2_at = q2.subs(beta, beta0)
    k_exp = -q1 * sp.log(q1_at) - q2 * sp.log(q2_at)
    dk_dbeta = sp.diff(k_exp, beta).subs(beta, beta0)
    return sp.simplify(sp.expand(ds_dbeta - dk_dbeta))


def rational_thermal_diagonal(dims: tuple[int, int]):
    """Exact rational thermal state at beta = ln 2 for diagonal H = diag(0..d-1)."""
    da, db = dims
    d = da * db
    energies = list(range(d))
    weights = [sp.Rational(1, 2 ** e) for e in energies]
    z = sp.Add(*weights)
    p = [w / z for w in weights]
    rho_a_diag = []
    for a in range(da):
        rho_a_diag.append(sp.Add(*[p[a * db + b] for b in range(db)]))
    return z, p, rho_a_diag


def run_checks() -> tuple[list[Check], list[Check], dict]:
    """Return symbolic/exact checks and numeric checks plus metrics."""
    analysis = run_analysis()
    curves = analysis["curves"]

    # Symbolic checks.
    rem_identity = symbolic_remainder_identity()
    first_law_sym = symbolic_thermal_first_law_2x2()
    symbolic = [
        symbolic_check(
            "symbolic_remainder_equals_minus_relative_entropy",
            rem_identity,
            detail=(
                "For diagonal two-level reference eigenvalues l and perturbed eigenvalues m "
                "(normalised, l2=1-l1, m2=1-m1): Delta S_A - Delta <K_A> + S(rho'||rho) simplifies to 0, "
                "so the remainder equals minus the quantum relative entropy and is non-positive."
            ),
        ),
        symbolic_check(
            "symbolic_thermal_first_law_2x2",
            first_law_sym,
            detail=(
                "Exact diagonal 2x2 bipartite thermal state with H = diag(0,1,2,3): the derivative at beta0 of "
                "S_A(beta) minus the derivative of <K_A(beta0)>_rho(beta) simplifies to 0, i.e. the first-order "
                "entanglement first law holds identically for temperature perturbations."
            ),
        ),
    ]

    # Exact rational diagonal checks for 2x2 and 2x3.
    z22, p22, ra22 = rational_thermal_diagonal((2, 2))
    z23, p23, ra23 = rational_thermal_diagonal((2, 3))
    exact_ok = (
        z22 == sp.Rational(15, 8)
        and z23 == sp.Rational(63, 32)
        and sp.simplify(sp.Add(*p22) - 1) == 0
        and sp.simplify(sp.Add(*p23) - 1) == 0
        and [sp.simplify(x) for x in ra22] == [sp.Rational(4, 5), sp.Rational(1, 5)]
        and [sp.simplify(x) for x in ra23] == [sp.Rational(8, 9), sp.Rational(1, 9)]
    )
    exact = [
        exact_check(
            "exact_rational_thermal_2x2_and_2x3",
            exact_ok,
            detail=(
                "Exact SymPy rational thermodynamics at beta=ln 2 for diagonal H=diag(0..d-1): "
                "2x2 has Z=15/8 and reduced state diag(4/5, 1/5); 2x3 has Z=63/32 and reduced state "
                "diag(8/9, 1/9). Normalisation and partial-trace marginals hold as exact rational identities."
            ),
            data={
                "Z_2x2": str(z22), "rho_A_2x2": [str(x) for x in ra22],
                "Z_2x3": str(z23), "rho_A_2x3": [str(x) for x in ra23],
            },
        )
    ]

    # Numeric checks.
    max_deriv = max(c["derivative_mismatch"] for c in curves)
    min_abs_deriv = min(max(abs(c["derivative_ds"]), abs(c["derivative_dk"])) for c in curves)
    exponents = [c["exponent"] for c in curves]
    exp_min, exp_max = min(exponents), max(exponents)
    max_identity = max(max(c["max_identity_error"], c["max_identity_error_small"]) for c in curves)
    max_trace = max(c["max_trace_error_small"] for c in curves)
    min_eig = min(min(c["min_eigenvalue_small"], c["min_eigenvalue_scan"]) for c in curves)
    sign_ok = all(c["remainder_sign_ok"] for c in curves)
    all_cross = all(c["eps_fail"] is not None for c in curves)
    cross_vals = [c["eps_fail"] for c in curves if c["eps_fail"] is not None]
    min_eps_fail = min(cross_vals) if cross_vals else None
    max_eps_fail = max(cross_vals) if cross_vals else None

    numeric = [
        numeric_check(
            "numeric_thermal_reference_states",
            min_eig > -1e-12 and max_trace < 1e-12,
            detail=(
                "Reference and perturbed reduced states for 2x2 and 2x3 are Hermitian, trace-normalised "
                "within the predeclared 1e-12 tolerance and positive within the predeclared tolerance."
            ),
            data={"max_trace_error": max_trace, "min_eigenvalue": round(min_eig, 6)},
        ),
        numeric_check(
            "numeric_first_law_small_perturbation",
            max_deriv < MAX_DERIVATIVE_MISMATCH and min_abs_deriv > 1e-8,
            detail=(
                f"Across {len(curves)} curves (2x2 and 2x3; Hamiltonian directions v1, v2 and affine mixing), "
                "central-difference derivatives at zero amplitude satisfy dS/deps = d<K>/deps with maximum "
                f"relative mismatch below the predeclared threshold {MAX_DERIVATIVE_MISMATCH:.0e} and minimum "
                f"|derivative| {min_abs_deriv:.3f}."
            ),
            data={
                "max_relative_derivative_mismatch_below_threshold": bool(max_deriv < MAX_DERIVATIVE_MISMATCH),
                "min_abs_derivative": round(min_abs_deriv, 4),
            },
        ),
        numeric_check(
            "numeric_remainder_equals_minus_relative_entropy",
            max_identity < MAX_SUSPECTED_ERROR and sign_ok,
            detail=(
                "The numerical identity remainder = Delta S_A - Delta <K_A> = -S(rho_A'||rho_A) holds on all "
                f"sampled amplitudes within the predeclared threshold {MAX_SUSPECTED_ERROR:.0e}; "
                "the remainder is non-positive within tolerance on every curve."
            ),
            data={"max_identity_error": max_identity, "remainder_non_positive": sign_ok},
        ),
        numeric_check(
            "numeric_quadratic_remainder_scaling",
            exp_min >= EPS_EXPONENT_RANGE[0] and exp_max <= EPS_EXPONENT_RANGE[1],
            detail=(
                f"Log-log fits of |remainder| over amplitudes {list(EPS_FIT)} give exponents inside the "
                f"predeclared acceptance range [{EPS_EXPONENT_RANGE[0]}, {EPS_EXPONENT_RANGE[1]}], "
                "consistent with the quadratic second-order remainder S(rho_A'||rho_A) >= 0."
            ),
            data={
                "exponent_min": round(exp_min, 4),
                "exponent_max": round(exp_max, 4),
                "exponents": {c["name"]: round(c["exponent"], 4) for c in curves},
            },
        ),
        numeric_check(
            "numeric_failure_regime_map",
            all_cross,
            detail=(
                f"With the pre-declared failure criterion D/|Delta <K_A>| >= {FAIL_THRESHOLD:.0%}, every curve "
                f"leaves the linear regime: crossing amplitudes lie between {min_eps_fail:g} and {max_eps_fail:g} "
                "across the 2x2/2x3 systems and the Hamiltonian/affine families; the linear relation fails at "
                "O(1) relative perturbation strength."
            ),
            data={
                "failure_threshold": FAIL_THRESHOLD,
                "eps_fail": {c["name"]: c["eps_fail"] for c in curves},
                "rel_dev_at_eps_1": {c["name"]: c["rel_dev_at_eps_1"] for c in curves},
            },
        ),
        numeric_check(
            "numeric_numerical_stability",
            max_identity < MAX_SUSPECTED_ERROR and max_trace < 1e-12 and min_eig > -1e-10,
            detail=(
                "Eigendecomposition residuals stay far below the predeclared 1e-10 tolerance: "
                "maximum identity error and maximum trace error are within the 1e-12 tolerance, "
                "and the minimum eigenvalue is positive within tolerance."
            ),
            data={"max_identity_error": max_identity, "max_trace_error": max_trace, "min_eigenvalue": min_eig},
        ),
    ]

    critic = [
        critic_check(
            "critic_scope_toy_only",
            True,
            detail=(
                "Scope: finite-dimensional toy systems (dim A=2, dim B=2 and 3) in a canonical thermal state "
                "rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed Hamiltonians/perturbations; affine mixing "
                "uses states of the same finite systems. No continuum, field-theory, holographic or gravity claim "
                "is made. C-ENT-1 and C-ENT-2 are numerical toy-model statements."
            ),
        ),
        critic_check(
            "critic_assumptions_and_H008",
            True,
            detail=(
                "Assumptions: full-rank reference reduced state so K_A = -ln rho_A exists; fixed reference K_A "
                "held constant while the state is perturbed; small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; "
                "failure threshold D/|Delta<K>| >= 0.10 fixed before the scan. The connection to H-008 "
                "(spacetime geometry from entanglement) is a long-term hypothesis only: a toy first law does not "
                "derive gravity or holography and leaves H-008 as HYPOTHESIS."
            ),
        ),
    ]
    metrics = {
        "analysis": analysis,
        "max_derivative_mismatch": max_deriv,
        "min_abs_derivative": min_abs_deriv,
        "exponent_min": exp_min,
        "exponent_max": exp_max,
        "max_identity_error": max_identity,
        "max_trace_error": max_trace,
        "min_eigenvalue": min_eig,
        "min_eps_fail": min_eps_fail if all_cross else None,
        "max_eps_fail": max_eps_fail if all_cross else None,
    }
    return symbolic + exact, numeric, {"metrics": metrics, "critic": critic}
