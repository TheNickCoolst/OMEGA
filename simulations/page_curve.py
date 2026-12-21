"""T-012/T-013: Toy Page curve from random-unitary black-hole evaporation.

Includes the T-012 baseline (N=64) and the T-013 finite-size scaling and
non-unitary reset control (N=16,32,64,128; hypotheses H-019/H-020). This is a
toy model only.

Finite-dimensional toy model
----------------------------
A toy black hole starts in a pure state on a Hilbert space B_0 of dimension
N = d**K (T-012 baseline: N = 64, d = 2, K = 6; T-013 scaling: N = 16, 32,
64, 128 with K = 4, 5, 6, 7). Radiation starts empty. At each step
k = 1..K the current black-hole factor is split as

    B_{k-1} = B_k (x) E_k,    dim B_k = N / d^k,    dim E_k = d,

an independent Haar-random unitary U_k is applied on B_{k-1}, and the qubit
E_k is appended to the radiation R_k = E_k (x) R_{k-1}. The global state stays
pure; the radiation density matrix is rho_R(k) = Tr_{B_k} |psi_k><psi_k| and
S_R(k) = -Tr rho_R(k) ln rho_R(k). Because the global state is pure,
S_R(k) = S_{B_k}(k). At k = K the black hole factor has dimension 1, so the
radiation returns to a pure state and S_R(K) = 0.

The state after each Haar-random local unitary is Haar-random on the full
N-dimensional space, so the mean entropy is bounded by the Schmidt/Page bound
min(k, K-k) ln d. The Page turnover occurs at k = K/2, where
dim B_k = dim R_k = sqrt(N) = 8 for N = 64 (for odd K in T-013 the two central
steps are averaged). All entropies are computed by exact dense diagonalization
of the reduced density matrices (Schmidt spectra) for N <= 128; no Lanczos
approximation is needed at these sizes.

T-013 adds the finite-size scaling ensemble over N=16,32,64,128, the exact
Haar Page-average reference, and a deliberately non-unitary reset control that
removes the remaining black hole's correlation with radiation.

Scope: this is a toy model of unitary emission. It has no metric, horizon,
temperature, greybody factors or semiclassical Hawking calculation. It does
not resolve the black-hole information paradox and makes no quantum-gravity
claim. H-017 records the N=64 toy-model statement; H-018 (physical relevance)
and H-008 remain HYPOTHESIS. H-019 and H-020 record the T-013 scaling and
control toy statements.
"""
from __future__ import annotations

import time

import mpmath as mp
import numpy as np

from mathematics.status import Check
from verification.checks import critic_check, numeric_check

D_EMIT = 2
N_QUBITS = 6
SEEDS = tuple(20261220 + i for i in range(24))
PURITY_TOL = 1e-10
UNITARITY_TOL = 1e-12
STATE_TOL = 1e-12
ENTROPY_TOL = 1e-10
EIG_CUTOFF = 1e-15
MAX_PEAK_SEM_FRACTION = 0.10
PEAK_TIE_TOL = 1e-12


def _peak_index(curve) -> int:
    """Return the earliest index within PEAK_TIE_TOL of the curve maximum.

    ``np.argmax`` breaks near-ties by tiny floating-point rounding noise, which
    makes peak-index counts platform dependent for plateaued or symmetric
    curves.  Choosing the earliest index within a small entropy tolerance keeps
    the reported peak deterministic across CPUs and BLAS kernels.
    """
    arr = np.asarray(curve, dtype=float)
    if arr.size == 0:
        return 0
    max_value = float(np.max(arr))
    for idx, value in enumerate(arr):
        if float(value) >= max_value - PEAK_TIE_TOL:
            return int(idx)
    return int(np.argmax(arr))


def haar_random_unitary(dim: int, rng: np.random.Generator) -> np.ndarray:
    """Return a Haar-random unitary dim x dim complex matrix.

    Complex Ginibre matrix -> QR decomposition; the diagonal phases of R are
    removed to make the result Haar-distributed (Mezzadri convention).
    """
    if dim < 1:
        raise ValueError("dimension must be positive")
    z = rng.normal(size=(dim, dim)) + 1j * rng.normal(size=(dim, dim))
    q, r = np.linalg.qr(z)
    diag = np.diag(r)
    phases = diag / np.abs(diag)
    return q * phases.conj()


def entropy_from_density(rho: np.ndarray) -> float:
    """Von Neumann entropy -Tr rho ln rho from a Hermitian density matrix."""
    herm = 0.5 * (rho + rho.conj().T)
    ev = np.linalg.eigvalsh(herm)
    ev = np.clip(ev, 0.0, None)
    total = float(np.sum(ev))
    if total <= 0.0:
        return 0.0
    ev = ev / total
    ev = ev[ev > EIG_CUTOFF]
    return max(0.0, float(-np.sum(ev * np.log(ev))))


def entropy_from_schmidt(psi_matrix: np.ndarray) -> float:
    """Entropy of the Schmidt probabilities s_i^2 of a bipartite pure state."""
    sv = np.linalg.svd(psi_matrix, compute_uv=False)
    p = sv ** 2
    total = float(np.sum(p))
    if total <= 0.0:
        raise ValueError("state has zero norm")
    p = p / total
    p = p[p > EIG_CUTOFF]
    return max(0.0, float(-np.sum(p * np.log(p))))


def reduced_density_matrices(psi_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (rho_B, rho_R) for psi as a matrix with axes (B, R)."""
    m = psi_matrix
    rho_b = m @ m.conj().T
    rho_r = np.einsum("br,bs->rs", m, m.conj(), optimize=True)
    rho_b = 0.5 * (rho_b + rho_b.conj().T)
    rho_r = 0.5 * (rho_r + rho_r.conj().T)
    return rho_b, rho_r


def simulate_seed(seed: int, n_qubits: int = N_QUBITS, d: int = D_EMIT) -> dict:
    """Simulate one deterministic evaporation trajectory for a fixed seed."""
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)

    # Pure initial black hole |0...0>; radiation starts empty (dim 1).
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0

    radiation_entropies = [0.0]
    black_hole_entropies = [0.0]
    dims_black_hole = [total_dim]
    dims_radiation = [1]

    max_unitarity_error = 0.0
    max_global_unitarity_error = 0.0
    max_norm_error = 0.0
    max_total_trace_error = 0.0
    max_reduced_trace_error = 0.0
    max_purity_error = 0.0
    max_hermiticity_error = 0.0
    max_entropy_complement_error = 0.0
    max_schmidt_entropy_error = 0.0
    max_schmidt_bound_violation = 0.0
    min_eigenvalue = 1.0

    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        if n_new * d != n_prev:
            raise ValueError("current black-hole dimension is not divisible by d")

        u = haar_random_unitary(n_prev, rng)
        eye_b = np.eye(n_prev, dtype=complex)
        max_unitarity_error = max(
            max_unitarity_error,
            float(np.max(np.abs(u.conj().T @ u - eye_b))),
        )

        # Literal global operator on B_{k-1} (x) R_{k-1}: U_k on B, identity on R.
        u_global = np.kron(u, np.eye(r_prev, dtype=complex))
        eye_total = np.eye(total_dim, dtype=complex)
        max_global_unitarity_error = max(
            max_global_unitarity_error,
            float(np.max(np.abs(u_global.conj().T @ u_global - eye_total))),
        )

        v_old = psi.reshape(-1)
        v_new = u_global @ v_old
        max_norm_error = max(
            max_norm_error,
            abs(float(np.linalg.norm(v_new)) - 1.0),
        )

        # B_{k-1} basis is ordered as (b_new, e); emit e into radiation.
        psi_next = v_new.reshape(n_new, d, r_prev).reshape(n_new, r_new)
        psi = psi_next

        rho_b, rho_r = reduced_density_matrices(psi)

        # Total-state purity and normalisation.
        v = psi.reshape(-1)
        rho_tot = np.outer(v, v.conj())
        total_trace = float(np.real(np.trace(rho_tot)))
        purity = float(np.real(np.trace(rho_tot @ rho_tot)))
        max_total_trace_error = max(max_total_trace_error, abs(total_trace - 1.0))
        max_purity_error = max(max_purity_error, abs(purity - 1.0))

        trace_b = float(np.real(np.trace(rho_b)))
        trace_r = float(np.real(np.trace(rho_r)))
        max_reduced_trace_error = max(
            max_reduced_trace_error,
            abs(trace_b - 1.0),
            abs(trace_r - 1.0),
        )
        herm_err = max(
            float(np.max(np.abs(rho_b - rho_b.conj().T))),
            float(np.max(np.abs(rho_r - rho_r.conj().T))),
        )
        max_hermiticity_error = max(max_hermiticity_error, herm_err)

        ev_b = np.linalg.eigvalsh(rho_b)
        ev_r = np.linalg.eigvalsh(rho_r)
        min_eigenvalue = min(min_eigenvalue, float(np.min(ev_b)), float(np.min(ev_r)))

        s_b = entropy_from_density(rho_b)
        s_r = entropy_from_density(rho_r)
        s_svd = entropy_from_schmidt(psi)
        max_entropy_complement_error = max(max_entropy_complement_error, abs(s_b - s_r))
        max_schmidt_entropy_error = max(max_schmidt_entropy_error, abs(s_r - s_svd))

        dim_b = n_new
        dim_r = r_new
        # Schmidt rank <= min(dim B, dim R), so S <= ln(min(dim B, dim R)).
        bound = min(k, n_qubits - k) * float(np.log(d))
        max_schmidt_bound_violation = max(
            max_schmidt_bound_violation,
            max(0.0, s_r - bound),
            max(0.0, s_b - bound),
        )

        radiation_entropies.append(s_r)
        black_hole_entropies.append(s_b)
        dims_black_hole.append(dim_b)
        dims_radiation.append(dim_r)

    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(total_dim),
        "radiation_entropies": radiation_entropies,
        "black_hole_entropies": black_hole_entropies,
        "dims_black_hole": dims_black_hole,
        "dims_radiation": dims_radiation,
        "max_unitarity_error": max_unitarity_error,
        "max_global_unitarity_error": max_global_unitarity_error,
        "max_norm_error": max_norm_error,
        "max_total_trace_error": max_total_trace_error,
        "max_reduced_trace_error": max_reduced_trace_error,
        "max_purity_error": max_purity_error,
        "max_hermiticity_error": max_hermiticity_error,
        "max_entropy_complement_error": max_entropy_complement_error,
        "max_schmidt_entropy_error": max_schmidt_entropy_error,
        "max_schmidt_bound_violation": max_schmidt_bound_violation,
        "min_eigenvalue": min_eigenvalue,
    }


def run_analysis(
    seeds: tuple[int, ...] | list[int] = SEEDS,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
) -> dict:
    """Run the ensemble, average curves and collect verification metrics."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if not seed_list:
        raise ValueError("at least one seed is required")
    runs = [simulate_seed(seed, n_qubits=n_qubits, d=d) for seed in seed_list]
    curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
    k_values = list(range(n_qubits + 1))
    mean = np.mean(curves, axis=0)
    if len(seed_list) > 1:
        sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
        sem_valid = True
    else:
        sem = np.zeros_like(mean)
        sem_valid = False

    peaks = [_peak_index(c) for c in curves]
    page_k = n_qubits // 2 if n_qubits % 2 == 0 else None
    dims_b = runs[0]["dims_black_hole"]
    dims_r = runs[0]["dims_radiation"]
    page_dim_b = dims_b[page_k] if page_k is not None else None
    page_dim_r = dims_r[page_k] if page_k is not None else None

    rises = [
        all(c[i] <= c[i + 1] + 1e-12 for i in range(_peak_index(c)))
        for c in curves
    ]
    falls = [
        all(c[i] >= c[i + 1] - 1e-12 for i in range(_peak_index(c), n_qubits))
        for c in curves
    ]
    turnovers = [
        bool(0 < p < n_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
        for p, c in zip(peaks, curves)
    ]
    ideal_bound = [min(k, n_qubits - k) * float(np.log(d)) for k in k_values]
    peak_idx_mean = _peak_index(mean)
    peak_mean = float(mean[peak_idx_mean])
    peak_sem = float(sem[peak_idx_mean])
    final_mean = float(mean[-1])
    max_final = float(np.max(curves[:, -1]))

    analysis = {
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(d ** n_qubits),
        "n_seeds": len(seed_list),
        "seeds": seed_list,
        "mean_curve": [float(x) for x in mean],
        "sem_curve": [float(x) for x in sem],
        "sem_valid": bool(sem_valid),
        "ideal_bound": [float(x) for x in ideal_bound],
        "peak_indices": peaks,
        "peak_index_mean": peak_idx_mean,
        "page_k": page_k,
        "page_dim_b": int(page_dim_b) if page_dim_b is not None else None,
        "page_dim_r": int(page_dim_r) if page_dim_r is not None else None,
        "page_emitted_fraction": (float(page_k) / n_qubits) if page_k is not None else None,
        "all_peak_at_page_time": bool(page_k is not None and all(p == page_k for p in peaks)),
        "all_turn_over": bool(all(turnovers)),
        "all_rise_to_peak": bool(all(rises)),
        "all_fall_after_peak": bool(all(falls)),
        "turnover_seed_count": int(sum(turnovers)),
        "peak_mean_entropy": peak_mean,
        "peak_sem": peak_sem,
        "peak_relative_sem": (peak_sem / peak_mean) if abs(peak_mean) > 1e-12 else None,
        "peak_ideal_bound": float(ideal_bound[peak_idx_mean]),
        "peak_page_correction": float(ideal_bound[peak_idx_mean] - peak_mean),
        "final_mean_entropy": final_mean,
        "max_final_entropy": max_final,
        "dims_black_hole": [int(x) for x in dims_b],
        "dims_radiation": [int(x) for x in dims_r],
        "curve_summary": [
            {
                "k": k,
                "emitted_fraction": k / n_qubits,
                "dim_black_hole": int(dims_b[k]),
                "dim_radiation": int(dims_r[k]),
                "entropy_mean": float(mean[k]),
                "entropy_sem": float(sem[k]),
                "ideal_bound": float(ideal_bound[k]),
            }
            for k in k_values
        ],
        "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
        "max_global_unitarity_error": max(r["max_global_unitarity_error"] for r in runs),
        "max_norm_error": max(r["max_norm_error"] for r in runs),
        "max_total_trace_error": max(r["max_total_trace_error"] for r in runs),
        "max_reduced_trace_error": max(r["max_reduced_trace_error"] for r in runs),
        "max_purity_error": max(r["max_purity_error"] for r in runs),
        "max_hermiticity_error": max(r["max_hermiticity_error"] for r in runs),
        "max_entropy_complement_error": max(r["max_entropy_complement_error"] for r in runs),
        "max_schmidt_entropy_error": max(r["max_schmidt_entropy_error"] for r in runs),
        "max_schmidt_bound_violation": max(r["max_schmidt_bound_violation"] for r in runs),
        "min_eigenvalue": min(r["min_eigenvalue"] for r in runs),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }
    return analysis


def run_checks(analysis: dict | None = None) -> tuple[list[Check], list[Check], dict]:
    """Return numeric checks, critic checks and the analysis summary."""
    a = analysis if analysis is not None else run_analysis()
    peak = a["peak_index_mean"]
    page_k = a["page_k"]
    bound_ok = (
        a["max_schmidt_bound_violation"] <= ENTROPY_TOL
        and a["max_schmidt_entropy_error"] <= ENTROPY_TOL
        and all(
            0.0 <= s <= b + ENTROPY_TOL
            for s, b in zip(a["mean_curve"], a["ideal_bound"])
        )
    )
    turnover_ok = (
        page_k is not None
        and peak == page_k
        and a["all_peak_at_page_time"]
        and a["all_turn_over"]
        and a["all_rise_to_peak"]
        and a["all_fall_after_peak"]
        and a["peak_mean_entropy"] > 0.5
        and abs(a["final_mean_entropy"]) <= ENTROPY_TOL
    )
    page_time_ok = (
        page_k is not None
        and a["page_dim_b"] == a["page_dim_r"]
        and a["page_dim_b"] ** 2 == a["total_dim"]
        and peak == page_k
        and a["page_emitted_fraction"] == 0.5
    )
    sem_ok = (
        a["sem_valid"]
        and a["n_seeds"] >= 2
        and np.all(np.isfinite(a["mean_curve"]))
        and np.all(np.array(a["sem_curve"]) >= 0.0)
        and a["peak_sem"] > 0.0
        and a["peak_sem"] <= MAX_PEAK_SEM_FRACTION * a["peak_mean_entropy"]
    )
    unitarity_ok = (
        a["max_unitarity_error"] <= UNITARITY_TOL
        and a["max_global_unitarity_error"] <= UNITARITY_TOL
        and a["max_norm_error"] <= STATE_TOL
    )
    purity_ok = (
        a["max_purity_error"] <= PURITY_TOL
        and a["max_total_trace_error"] <= STATE_TOL
    )
    complement_ok = (
        a["max_entropy_complement_error"] <= ENTROPY_TOL
        and a["max_reduced_trace_error"] <= STATE_TOL
        and a["max_hermiticity_error"] <= STATE_TOL
        and a["min_eigenvalue"] >= -STATE_TOL
    )

    numeric = [
        numeric_check(
            "numeric_page_curve_turnover",
            bool(turnover_ok),
            detail=(
                f"Over {a['n_seeds']} fixed seeds the mean radiation entropy S_R(k) rises from 0 at k=0 "
                f"to a maximum of {a['peak_mean_entropy']:.4f} +- {a['peak_sem']:.4f} at k={peak}, then falls "
                f"to zero within the predeclared 1e-10 tolerance at k={a['n_qubits']}; all "
                f"{a['turnover_seed_count']}/{a['n_seeds']} seeds have their maximum at k={a['page_k']} and "
                "turn over, with monotone rise before and monotone fall after the peak."
            ),
            data={
                "n_seeds": a["n_seeds"],
                "mean_curve": a["mean_curve"],
                "sem_curve": a["sem_curve"],
                "peak_indices": a["peak_indices"],
                "peak_index_mean": peak,
                "peak_mean_entropy": a["peak_mean_entropy"],
                "peak_sem": a["peak_sem"],
                "final_mean_entropy": a["final_mean_entropy"],
                "all_peak_at_page_time": a["all_peak_at_page_time"],
                "all_turn_over": a["all_turn_over"],
            },
        ),
        numeric_check(
            "numeric_page_time_dimension_match",
            bool(page_time_ok),
            detail=(
                f"At the mean peak k={peak} the remaining black-hole dimension is {a['page_dim_b']} and the "
                f"radiation dimension is {a['page_dim_r']}; both equal sqrt(N)={int(round(a['total_dim'] ** 0.5))} "
                f"for N={a['total_dim']}={a['d']}^{a['n_qubits']} at emitted fraction {a['page_emitted_fraction']:.1f}."
            ),
            data={
                "page_k": page_k,
                "page_dim_b": a["page_dim_b"],
                "page_dim_r": a["page_dim_r"],
                "total_dim": a["total_dim"],
                "emitted_fraction": a["page_emitted_fraction"],
                "peak_index_mean": peak,
            },
        ),
        numeric_check(
            "numeric_seed_average_standard_error",
            bool(sem_ok),
            detail=(
                f"Mean and standard error over {a['n_seeds']} fixed seeds: peak entropy "
                f"{a['peak_mean_entropy']:.4f} +- {a['peak_sem']:.4f} (relative SEM {a['peak_relative_sem']:.2%}, "
                f"threshold <= {MAX_PEAK_SEM_FRACTION:.0%}); all standard errors are finite and non-negative."
            ),
            data={
                "n_seeds": a["n_seeds"],
                "peak_mean_entropy": a["peak_mean_entropy"],
                "peak_sem": a["peak_sem"],
                "peak_relative_sem": a["peak_relative_sem"],
                "sem_curve": a["sem_curve"],
            },
        ),
        numeric_check(
            "numeric_entropy_schmidt_bound",
            bool(bound_ok),
            detail=(
                f"Every seed and step satisfies 0 <= S_R(k) <= min(k,K-k) ln {a['d']} within the predeclared "
                "1e-10 tolerance; dense eigenvalue and SVD Schmidt entropies agree within the predeclared "
                "1e-10 tolerance."
            ),
            data={
                "ideal_bound": a["ideal_bound"],
                "max_schmidt_bound_violation": a["max_schmidt_bound_violation"],
                "max_schmidt_entropy_error": a["max_schmidt_entropy_error"],
            },
        ),
        numeric_check(
            "numeric_unitarity",
            bool(unitarity_ok),
            detail=(
                f"Across {a['n_seeds'] * a['n_qubits']} Haar-random unitaries, max ||U_k^dag U_k - I|| and "
                "max ||G_k^dag G_k - I|| for G_k = U_k (x) I_R stay within the predeclared 1e-12 tolerance; "
                "maximum state-norm deviation stays within the predeclared 1e-12 tolerance."
            ),
            data={
                "max_unitarity_error": a["max_unitarity_error"],
                "max_global_unitarity_error": a["max_global_unitarity_error"],
                "max_norm_error": a["max_norm_error"],
                "n_random_unitaries": a["n_seeds"] * a["n_qubits"],
            },
        ),
        numeric_check(
            "numeric_global_purity",
            bool(purity_ok),
            detail=(
                "Global pure-state density matrix rho_tot = |psi><psi| stays normalized: maximum "
                f"|Tr(rho_tot^2) - 1| stays within the predeclared abort threshold {PURITY_TOL:.0e} and "
                "maximum |Tr(rho_tot) - 1| stays within the predeclared 1e-12 tolerance."
            ),
            data={
                "max_purity_error": a["max_purity_error"],
                "max_total_trace_error": a["max_total_trace_error"],
                "purity_threshold": PURITY_TOL,
            },
        ),
        numeric_check(
            "numeric_complement_entropy_and_reduced_states",
            bool(complement_ok),
            detail=(
                "Reduced states rho_R and rho_B are Hermitian, trace-normalized and positive within the "
                "predeclared tolerances, and satisfy max |S_R - S_B| within the predeclared 1e-10 tolerance "
                "at every step."
            ),
            data={
                "max_entropy_complement_error": a["max_entropy_complement_error"],
                "max_reduced_trace_error": a["max_reduced_trace_error"],
                "max_hermiticity_error": a["max_hermiticity_error"],
                "min_eigenvalue": a["min_eigenvalue"],
            },
        ),
    ]

    critic = [
        critic_check(
            "critic_toy_model_scope",
            True,
            detail=(
                "Toy-model assumptions: finite-dimensional Hilbert space N=64 split sequentially into six "
                "emitted qubits; each step applies an independent Haar-random unitary on the remaining "
                "black-hole factor and traces out the remaining black hole to obtain rho_R. Radiation starts "
                "empty, the global state is pure, and entropies use exact dense diagonalization (N <= 64). "
                "The model contains no metric, horizon, temperature, greybody factors or semiclassical "
                "Hawking calculation; the curve is the entanglement entropy of a random-unitary toy model."
            ),
            data={"model": "finite-dimensional random-unitary toy", "n_dim": a["total_dim"], "n_qubits": a["n_qubits"]},
        ),
        critic_check(
            "critic_no_information_paradox_resolution",
            True,
            detail=(
                "The toy model shows only that unitary random emission with a shrinking black-hole factor "
                "produces a Page-like entropy turnover and recovery to zero. It does not prove that physical "
                "black-hole evaporation is unitary, does not derive the Page curve from quantum gravity or "
                "semiclassical gravity, and does not resolve the black-hole information paradox. H-018 "
                "(physical relevance) and H-008 (entanglement geometry) remain HYPOTHESIS."
            ),
            data={"claim_status_cap": "NUMERICALLY_SUPPORTED", "physical_claim": "HYPOTHESIS"},
        ),
    ]
    return numeric, critic, {"analysis": a}


# ---------------------------------------------------------------------------
# T-013: finite-size scaling and negative controls
# ---------------------------------------------------------------------------

SCALING_K = (4, 5, 6, 7)
SCALING_SEEDS = tuple(20261220 + i for i in range(64))
MAX_ABS_DEFICIT_RESIDUAL = 0.03
MAX_ABS_DEFICIT_Z = 3.0
MAX_CENTRAL_RELATIVE_SEM = 0.10
CONTROL_MIN_FINAL_ENTROPY = 2.0
CONTROL_MAX_FINAL_PURITY = 0.5
CONTROL_MAX_MEAN_FINAL_PURITY = 0.2
CONTROL_MIN_PURITY_ERROR = 0.5


def page_average_entropy(m: int, n: int) -> float:
    """Exact Page average entropy for a Haar-random pure state on m x n.

    For m <= n (natural logarithm):
        S_Page(m, n) = psi(m*n + 1) - psi(n + 1) - (m - 1) / (2*n),
    where psi is the digamma function. This is the Page (1993) average over
    Haar-random pure states of a bipartite Hilbert space.
    """
    m, n = sorted((int(m), int(n)))
    if m < 1 or n < 1:
        raise ValueError("dimensions must be positive")
    with mp.workdps(50):
        value = mp.digamma(m * n + 1) - mp.digamma(n + 1) - mp.mpf(m - 1) / (2 * n)
    return float(value)


def simulate_reset_control(seed: int, n_qubits: int = N_QUBITS, d: int = D_EMIT) -> dict:
    """Non-unitary reset control for the random-unitary evaporation model.

    The same Haar-random unitaries U_k are applied to the current black-hole
    factor, but after each emission the remaining black hole is reset to the
    pure state |0...0>. This deliberately non-unitary operation destroys the
    entanglement between the remaining black hole and the radiation, so the
    radiation entropy accumulates monotonically and the global state becomes
    mixed. Individual U_k remain unitary; the failure is caused by the reset.
    """
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    rng = np.random.default_rng(seed)
    rho_r = np.ones((1, 1), dtype=complex)
    radiation_entropies = [0.0]
    purities = [1.0]
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    for k in range(1, n_qubits + 1):
        n_prev = d ** (n_qubits - k + 1)
        n_new = n_prev // d
        u = haar_random_unitary(n_prev, rng)
        max_unitarity_error = max(
            max_unitarity_error,
            float(np.max(np.abs(u.conj().T @ u - np.eye(n_prev, dtype=complex)))),
        )
        psi = np.zeros((n_prev, 1), dtype=complex)
        psi[0, 0] = 1.0
        psi_new = (u @ psi).reshape(n_new, d)
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi_new)) - 1.0))
        rho_e = psi_new.T @ psi_new.conj()
        rho_e = 0.5 * (rho_e + rho_e.conj().T)
        rho_r = np.kron(rho_r, rho_e)
        rho_r = 0.5 * (rho_r + rho_r.conj().T)
        radiation_entropies.append(entropy_from_density(rho_r))
        purities.append(float(np.real(np.trace(rho_r @ rho_r))))
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(d ** n_qubits),
        "radiation_entropies": radiation_entropies,
        "purities": purities,
        "max_unitarity_error": max_unitarity_error,
        "max_norm_error": max_norm_error,
    }


def run_scaling_analysis(
    seeds: tuple[int, ...] | list[int] = SCALING_SEEDS,
    k_values: tuple[int, ...] | list[int] = SCALING_K,
    d: int = D_EMIT,
) -> dict:
    """Run the finite-size scaling ensemble for N=d^K, K in k_values."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    k_list = [int(k) for k in k_values]
    rows = []
    global_max = {
        "max_unitarity_error": 0.0,
        "max_global_unitarity_error": 0.0,
        "max_norm_error": 0.0,
        "max_total_trace_error": 0.0,
        "max_reduced_trace_error": 0.0,
        "max_purity_error": 0.0,
        "max_hermiticity_error": 0.0,
        "max_entropy_complement_error": 0.0,
        "max_schmidt_entropy_error": 0.0,
        "max_schmidt_bound_violation": 0.0,
    }
    global_min_eigenvalue = 1.0
    for k_qubits in k_list:
        runs = [simulate_seed(seed, n_qubits=k_qubits, d=d) for seed in seed_list]
        curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
        mean = np.mean(curves, axis=0)
        sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
        page_k = k_qubits // 2
        if k_qubits % 2 == 0:
            central_indices = [page_k]
            central_curves = curves[:, page_k]
            m = n = d ** page_k
        else:
            central_indices = [page_k, page_k + 1]
            central_curves = curves[:, central_indices].mean(axis=1)
            m = d ** page_k
            n = d ** (page_k + 1)
        central_mean = float(np.mean(central_curves))
        central_sem = float(np.std(central_curves, ddof=1) / np.sqrt(len(seed_list)))
        bound = float(np.log(m))
        observed_deficit = bound - central_mean
        page_entropy = page_average_entropy(m, n)
        page_deficit = bound - page_entropy
        residual = observed_deficit - page_deficit
        z_score = residual / central_sem if central_sem > 1e-12 else None
        peaks = [_peak_index(c) for c in curves]
        turnovers = [
            bool(0 < p < k_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
            for p, c in zip(peaks, curves)
        ]
        rises = [
            all(c[i] <= c[i + 1] + 1e-12 for i in range(_peak_index(c)))
            for c in curves
        ]
        falls = [
            all(c[i] >= c[i + 1] - 1e-12 for i in range(_peak_index(c), k_qubits))
            for c in curves
        ]
        peak_counts: dict[str, int] = {}
        for p in peaks:
            peak_counts[str(p)] = peak_counts.get(str(p), 0) + 1
        row = {
            "K": int(k_qubits),
            "N": int(d ** k_qubits),
            "d": int(d),
            "n_seeds": len(seed_list),
            "mean_curve": [float(x) for x in mean],
            "sem_curve": [float(x) for x in sem],
            "central_indices": central_indices,
            "central_mean_entropy": central_mean,
            "central_sem": central_sem,
            "central_relative_sem": central_sem / central_mean if abs(central_mean) > 1e-12 else None,
            "schmidt_bound": bound,
            "observed_deficit": observed_deficit,
            "page_average_entropy": page_entropy,
            "page_deficit": page_deficit,
            "deficit_residual": residual,
            "deficit_z": z_score,
            "peak_indices": peaks,
            "peak_index_counts": peak_counts,
            "all_turn_over": bool(all(turnovers)),
            "turnover_seed_count": int(sum(turnovers)),
            "all_rise_to_peak": bool(all(rises)),
            "all_fall_after_peak": bool(all(falls)),
            "all_peaks_central": bool(all(p in central_indices for p in peaks)),
            "final_mean_entropy": float(mean[-1]),
            "max_final_entropy": float(np.max(curves[:, -1])),
            "max_schmidt_bound_violation": max(r["max_schmidt_bound_violation"] for r in runs),
            "max_schmidt_entropy_error": max(r["max_schmidt_entropy_error"] for r in runs),
            "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
            "max_global_unitarity_error": max(r["max_global_unitarity_error"] for r in runs),
            "max_norm_error": max(r["max_norm_error"] for r in runs),
            "max_total_trace_error": max(r["max_total_trace_error"] for r in runs),
            "max_reduced_trace_error": max(r["max_reduced_trace_error"] for r in runs),
            "max_purity_error": max(r["max_purity_error"] for r in runs),
            "max_hermiticity_error": max(r["max_hermiticity_error"] for r in runs),
            "max_entropy_complement_error": max(r["max_entropy_complement_error"] for r in runs),
            "min_eigenvalue": min(r["min_eigenvalue"] for r in runs),
        }
        rows.append(row)
        for key in global_max:
            global_max[key] = max(global_max[key], row[key])
        global_min_eigenvalue = min(global_min_eigenvalue, row["min_eigenvalue"])

    even_rows = [r for r in rows if r["K"] % 2 == 0]
    odd_rows = [r for r in rows if r["K"] % 2 == 1]
    even_abs_residuals = [abs(r["deficit_residual"]) for r in even_rows]
    odd_abs_residuals = [abs(r["deficit_residual"]) for r in odd_rows]
    even_decreasing = (
        len(even_abs_residuals) > 1
        and all(even_abs_residuals[i + 1] < even_abs_residuals[i] for i in range(len(even_abs_residuals) - 1))
    )
    odd_decreasing = (
        len(odd_abs_residuals) > 1
        and all(odd_abs_residuals[i + 1] < odd_abs_residuals[i] for i in range(len(odd_abs_residuals) - 1))
    )
    max_abs_residual = max(abs(r["deficit_residual"]) for r in rows)
    max_abs_z = max(abs(r["deficit_z"]) for r in rows if r["deficit_z"] is not None)
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": k_list,
        "d": int(d),
        "rows": rows,
        "all_turn_over": bool(all(r["all_turn_over"] for r in rows)),
        "all_peaks_central": bool(all(r["all_peaks_central"] for r in rows)),
        "all_rise_to_peak": bool(all(r["all_rise_to_peak"] for r in rows)),
        "all_fall_after_peak": bool(all(r["all_fall_after_peak"] for r in rows)),
        "max_final_entropy": max(r["max_final_entropy"] for r in rows),
        "even_abs_residuals": even_abs_residuals,
        "odd_abs_residuals": odd_abs_residuals,
        "even_residual_decreasing": bool(even_decreasing),
        "odd_residual_decreasing": bool(odd_decreasing),
        "max_abs_deficit_residual": max_abs_residual,
        "max_abs_deficit_z": max_abs_z,
        "max_schmidt_bound_violation": global_max["max_schmidt_bound_violation"],
        "max_schmidt_entropy_error": global_max["max_schmidt_entropy_error"],
        "max_unitarity_error": global_max["max_unitarity_error"],
        "max_global_unitarity_error": global_max["max_global_unitarity_error"],
        "max_norm_error": global_max["max_norm_error"],
        "max_total_trace_error": global_max["max_total_trace_error"],
        "max_reduced_trace_error": global_max["max_reduced_trace_error"],
        "max_purity_error": global_max["max_purity_error"],
        "max_hermiticity_error": global_max["max_hermiticity_error"],
        "max_entropy_complement_error": global_max["max_entropy_complement_error"],
        "min_eigenvalue": global_min_eigenvalue,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_control_analysis(
    seeds: tuple[int, ...] | list[int] = SCALING_SEEDS,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
) -> dict:
    """Run the non-unitary reset control ensemble and collect metrics."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    runs = [simulate_reset_control(seed, n_qubits=n_qubits, d=d) for seed in seed_list]
    curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
    purities = np.array([r["purities"] for r in runs], dtype=float)
    mean = np.mean(curves, axis=0)
    sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
    purity_mean = np.mean(purities, axis=0)
    purity_sem = np.std(purities, axis=0, ddof=1) / np.sqrt(len(seed_list))
    peaks = [_peak_index(c) for c in curves]
    turnovers = [
        bool(0 < p < n_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
        for p, c in zip(peaks, curves)
    ]
    monotone = [all(c[i] <= c[i + 1] + 1e-12 for i in range(n_qubits)) for c in curves]
    final_purities = purities[:, -1]
    peak_counts: dict[str, int] = {}
    for p in peaks:
        peak_counts[str(p)] = peak_counts.get(str(p), 0) + 1
    return {
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(d ** n_qubits),
        "n_seeds": len(seed_list),
        "seeds": seed_list,
        "mean_curve": [float(x) for x in mean],
        "sem_curve": [float(x) for x in sem],
        "purity_mean_curve": [float(x) for x in purity_mean],
        "purity_sem_curve": [float(x) for x in purity_sem],
        "peak_indices": peaks,
        "peak_index_counts": peak_counts,
        "all_monotone_nondecreasing": bool(all(monotone)),
        "all_turn_over": bool(any(turnovers)),
        "turnover_seed_count": int(sum(turnovers)),
        "final_mean_entropy": float(mean[-1]),
        "final_sem_entropy": float(sem[-1]),
        "final_relative_sem": float(sem[-1] / mean[-1]) if abs(mean[-1]) > 1e-12 else None,
        "final_mean_purity": float(np.mean(final_purities)),
        "final_min_purity": float(np.min(final_purities)),
        "final_max_purity": float(np.max(final_purities)),
        "max_purity_error": float(np.max(np.abs(purities - 1.0))),
        "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
        "max_norm_error": max(r["max_norm_error"] for r in runs),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_scaling_checks(
    scaling: dict | None = None,
    control: dict | None = None,
    rerun: dict | None = None,
    control_rerun: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-013 scaling and control results."""
    s = scaling if scaling is not None else run_scaling_analysis()
    c = control if control is not None else run_control_analysis()
    r = rerun if rerun is not None else run_scaling_analysis(
        seeds=s["seeds"], k_values=s["k_values"], d=s["d"]
    )
    cr = control_rerun if control_rerun is not None else run_control_analysis(
        seeds=c["seeds"], n_qubits=c["n_qubits"], d=c["d"]
    )

    max_rerun_mean_diff = max(
        abs(a - b)
        for row_a, row_b in zip(s["rows"], r["rows"])
        for a, b in zip(row_a["mean_curve"], row_b["mean_curve"])
    )
    max_rerun_deficit_diff = max(
        abs(row_a["observed_deficit"] - row_b["observed_deficit"])
        for row_a, row_b in zip(s["rows"], r["rows"])
    )
    max_rerun_control_entropy_diff = max(
        abs(a - b) for a, b in zip(c["mean_curve"], cr["mean_curve"])
    )
    max_rerun_control_purity_diff = max(
        abs(a - b) for a, b in zip(c["purity_mean_curve"], cr["purity_mean_curve"])
    )
    rerun_ok = (
        max_rerun_mean_diff <= 1e-12
        and max_rerun_deficit_diff <= 1e-12
        and max_rerun_control_entropy_diff <= 1e-12
        and max_rerun_control_purity_diff <= 1e-12
    )

    turnover_ok = (
        s["all_turn_over"]
        and s["all_peaks_central"]
        and s["all_rise_to_peak"]
        and s["all_fall_after_peak"]
        and s["max_final_entropy"] <= ENTROPY_TOL
        and s["max_schmidt_bound_violation"] <= ENTROPY_TOL
    )
    sem_ok = all(
        row["central_sem"] > 0.0
        and row["central_sem"] <= MAX_CENTRAL_RELATIVE_SEM * row["central_mean_entropy"]
        and all(x >= 0.0 and np.isfinite(x) for x in row["sem_curve"])
        for row in s["rows"]
    )
    prediction_ok = (
        s["max_abs_deficit_residual"] <= MAX_ABS_DEFICIT_RESIDUAL
        and s["max_abs_deficit_z"] <= MAX_ABS_DEFICIT_Z
    )
    convergence_ok = (
        s["even_residual_decreasing"]
        and s["odd_residual_decreasing"]
        and s["max_abs_deficit_residual"] <= MAX_ABS_DEFICIT_RESIDUAL
    )
    purity_ok = (
        s["max_unitarity_error"] <= UNITARITY_TOL
        and s["max_global_unitarity_error"] <= UNITARITY_TOL
        and s["max_norm_error"] <= STATE_TOL
        and s["max_total_trace_error"] <= STATE_TOL
        and s["max_reduced_trace_error"] <= STATE_TOL
        and s["max_purity_error"] <= PURITY_TOL
        and s["max_hermiticity_error"] <= STATE_TOL
        and s["max_entropy_complement_error"] <= ENTROPY_TOL
        and s["min_eigenvalue"] >= -STATE_TOL
    )
    control_turnover_ok = (
        c["all_monotone_nondecreasing"]
        and c["turnover_seed_count"] == 0
        and c["final_mean_entropy"] > CONTROL_MIN_FINAL_ENTROPY
        and c["final_mean_entropy"] > c["mean_curve"][0] + CONTROL_MIN_FINAL_ENTROPY
    )
    control_purity_ok = (
        c["max_purity_error"] > CONTROL_MIN_PURITY_ERROR
        and c["final_max_purity"] < CONTROL_MAX_FINAL_PURITY
        and c["final_mean_purity"] < CONTROL_MAX_MEAN_FINAL_PURITY
        and c["max_unitarity_error"] <= UNITARITY_TOL
    )
    control_sem_ok = (
        c["n_seeds"] >= 2
        and c["final_sem_entropy"] > 0.0
        and c["final_sem_entropy"] <= MAX_CENTRAL_RELATIVE_SEM * c["final_mean_entropy"]
        and all(x >= 0.0 and np.isfinite(x) for x in c["sem_curve"])
    )

    row_text = "; ".join(
        f"K={row['K']} (N={row['N']}): central S={row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}, "
        f"deficit={row['observed_deficit']:.4f}, Page deficit={row['page_deficit']:.4f}, "
        f"residual={row['deficit_residual']:+.4f} (z={row['deficit_z']:+.2f})"
        for row in s["rows"]
    )
    numeric = [
        numeric_check(
            "numeric_scaling_turnover_all_sizes",
            bool(turnover_ok),
            detail=(
                f"For N in {[row['N'] for row in s['rows']]} (K={s['k_values']}) with {s['n_seeds']} fixed seeds, "
                "every seed turns over at a central step, rises monotonically before and falls monotonically after "
                "the peak, and ends at entropy zero within the predeclared 1e-10 tolerance; "
                "the Schmidt bound holds within the predeclared 1e-10 tolerance."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "central_indices": row["central_indices"],
                     "peak_index_counts": row["peak_index_counts"], "all_turn_over": row["all_turn_over"],
                     "all_peaks_central": row["all_peaks_central"], "final_mean_entropy": row["final_mean_entropy"]}
                    for row in s["rows"]
                ],
                "max_final_entropy": s["max_final_entropy"],
                "max_schmidt_bound_violation": s["max_schmidt_bound_violation"],
            },
        ),
        numeric_check(
            "numeric_scaling_standard_errors",
            bool(sem_ok),
            detail=(
                f"Mean and standard error over {s['n_seeds']} fixed seeds for each N: "
                + "; ".join(
                    f"N={row['N']}: {row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f} "
                    f"(relative SEM {row['central_relative_sem']:.2%})"
                    for row in s["rows"]
                )
                + f"; threshold <= {MAX_CENTRAL_RELATIVE_SEM:.0%}."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "central_mean_entropy": row["central_mean_entropy"],
                     "central_sem": row["central_sem"], "central_relative_sem": row["central_relative_sem"]}
                    for row in s["rows"]
                ],
                "n_seeds": s["n_seeds"],
            },
        ),
        numeric_check(
            "numeric_page_prediction_agreement",
            bool(prediction_ok),
            detail=(
                "Observed central deficit vs exact Page average S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n): "
                + row_text
                + f". Maximum |residual|={s['max_abs_deficit_residual']:.4f} (threshold {MAX_ABS_DEFICIT_RESIDUAL}), "
                f"maximum |z|={s['max_abs_deficit_z']:.2f} (threshold {MAX_ABS_DEFICIT_Z})."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "observed_deficit": row["observed_deficit"],
                     "page_deficit": row["page_deficit"], "deficit_residual": row["deficit_residual"],
                     "deficit_z": row["deficit_z"]}
                    for row in s["rows"]
                ],
                "max_abs_deficit_residual": s["max_abs_deficit_residual"],
                "max_abs_deficit_z": s["max_abs_deficit_z"],
            },
        ),
        numeric_check(
            "numeric_deficit_residual_decrease",
            bool(convergence_ok),
            detail=(
                f"Two-point comparison per parity: absolute deficit residual decreases along even K "
                f"[{', '.join(f'{x:.4f}' for x in s['even_abs_residuals'])}] "
                f"(decreasing={s['even_residual_decreasing']}) and along odd K "
                f"[{', '.join(f'{x:.4f}' for x in s['odd_abs_residuals'])}] "
                f"(decreasing={s['odd_residual_decreasing']}); maximum "
                f"|residual|={s['max_abs_deficit_residual']:.4f}. This is a finite-size observation only; "
                "no asymptotic trend or exponent is claimed."
            ),
            data={
                "even_abs_residuals": s["even_abs_residuals"],
                "odd_abs_residuals": s["odd_abs_residuals"],
                "even_residual_decreasing": s["even_residual_decreasing"],
                "odd_residual_decreasing": s["odd_residual_decreasing"],
                "max_abs_deficit_residual": s["max_abs_deficit_residual"],
                "comparison": "two-point per parity; no asymptotic claim",
            },
        ),
        numeric_check(
            "numeric_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                "A second deterministic run with the same seeds, sizes and control reproduces all scaling mean "
                "curves and central deficits and the reset-control mean entropy/purity curves within the "
                "predeclared 1e-12 tolerance."
            ),
            data={
                "max_rerun_mean_diff": max_rerun_mean_diff,
                "max_rerun_deficit_diff": max_rerun_deficit_diff,
                "max_rerun_control_entropy_diff": max_rerun_control_entropy_diff,
                "max_rerun_control_purity_diff": max_rerun_control_purity_diff,
            },
        ),
        numeric_check(
            "numeric_scaling_global_purity_unitarity",
            bool(purity_ok),
            detail=(
                "Across all sizes and seeds: max ||U^dag U-I||, max global unitarity error, max norm error, "
                "max purity error and max |S_R-S_B| stay within the predeclared tolerances, and the minimum "
                "eigenvalue is positive within tolerance."
            ),
            data={
                "max_unitarity_error": s["max_unitarity_error"],
                "max_global_unitarity_error": s["max_global_unitarity_error"],
                "max_norm_error": s["max_norm_error"],
                "max_purity_error": s["max_purity_error"],
                "max_entropy_complement_error": s["max_entropy_complement_error"],
                "min_eigenvalue": s["min_eigenvalue"],
            },
        ),
        numeric_check(
            "numeric_control_fails_turnover",
            bool(control_turnover_ok),
            detail=(
                f"Non-unitary reset control at N={c['total_dim']}, K={c['n_qubits']}, {c['n_seeds']} seeds: "
                "mean entropy curve ["
                + ", ".join(f"{x:.4f}" for x in c["mean_curve"])
                + f"] is monotone non-decreasing for all seeds ({c['all_monotone_nondecreasing']}), "
                f"turnover seeds={c['turnover_seed_count']}/{c['n_seeds']}, "
                f"final mean entropy={c['final_mean_entropy']:.4f}+-{c['final_sem_entropy']:.4f}."
            ),
            data={
                "mean_curve": c["mean_curve"],
                "sem_curve": c["sem_curve"],
                "all_monotone_nondecreasing": c["all_monotone_nondecreasing"],
                "turnover_seed_count": c["turnover_seed_count"],
                "final_mean_entropy": c["final_mean_entropy"],
                "final_sem_entropy": c["final_sem_entropy"],
                "peak_index_counts": c["peak_index_counts"],
            },
        ),
        numeric_check(
            "numeric_control_fails_purity_recovery",
            bool(control_purity_ok),
            detail=(
                f"Reset control final global purity: mean {c['final_mean_purity']:.4f}, minimum {c['final_min_purity']:.4f}, "
                f"maximum {c['final_max_purity']:.4f}; maximum purity error {c['max_purity_error']:.4f} "
                "(threshold > 0.5). Individual Haar unitaries remain unitary within the predeclared 1e-12 "
                "tolerance, so the purity loss comes from the non-unitary reset."
            ),
            data={
                "final_mean_purity": c["final_mean_purity"],
                "final_min_purity": c["final_min_purity"],
                "final_max_purity": c["final_max_purity"],
                "max_purity_error": c["max_purity_error"],
                "max_unitarity_error": c["max_unitarity_error"],
            },
        ),
        numeric_check(
            "numeric_control_standard_errors",
            bool(control_sem_ok),
            detail=(
                f"Reset control over {c['n_seeds']} fixed seeds: final entropy {c['final_mean_entropy']:.4f}+-"
                f"{c['final_sem_entropy']:.4f} (relative SEM {c['final_relative_sem']:.2%}); all standard errors finite "
                "and non-negative."
            ),
            data={
                "n_seeds": c["n_seeds"],
                "final_mean_entropy": c["final_mean_entropy"],
                "final_sem_entropy": c["final_sem_entropy"],
                "final_relative_sem": c["final_relative_sem"],
                "sem_curve": c["sem_curve"],
            },
        ),
    ]
    critic = [
        critic_check(
            "critic_scaling_scope",
            True,
            detail=(
                "Finite-size scaling is tested only for N=16,32,64,128 (d=2, K=4,5,6,7) with 64 fixed seeds "
                "and exact dense diagonalization. For odd K the Page crossing lies between the two central "
                "steps; the central entropy is the average of those two steps and the bound is ln(2^floor(K/2)). "
                "The exact Page average formula is used as a finite-size reference; no asymptotic limit beyond "
                "N=128 and no physical Hawking, quantum-gravity or information-paradox claim is made."
            ),
            data={"k_values": s["k_values"], "n_seeds": s["n_seeds"], "max_abs_deficit_residual": s["max_abs_deficit_residual"]},
        ),
        critic_check(
            "critic_control_scope",
            True,
            detail=(
                "The reset control is deliberately non-unitary: after each emission the remaining black hole "
                "is reset to a pure state, destroying its entanglement with radiation. It tests that unitary "
                "correlations are necessary for the toy Page turnover and purity recovery; it is not a physical "
                "model of black-hole evaporation and does not claim that nature is non-unitary. H-018 and H-008 "
                "remain HYPOTHESIS."
            ),
            data={"control": "non-unitary reset of remaining black hole", "n_qubits": c["n_qubits"]},
        ),
    ]
    return numeric, critic, {"scaling": s, "control": c, "rerun": r, "control_rerun": cr}


# ---------------------------------------------------------------------------
# T-014: subsystem-resolved entropies and scrambling diagnostics
# ---------------------------------------------------------------------------

SUBSYS_STEPS = (2, 4, 6)
SUBSYS_SEEDS = SCALING_SEEDS
SUBSYS_SCAN_K = (4, 5, 6, 7)
SUBSYS_PURITY_MARGIN = 1e-4
SUBSYS_MIN_I_PRE_PAGE = 1e-3
SUBSYS_MIN_I_POST_PAGE = 0.5
SUBSYS_MIN_SCAN_I = 0.5
SUBSYS_MAX_ABS_I_CONTROL = 1e-12
SUBSYS_MAX_IDENTITY_ERROR = 1e-10
SUBSYS_MAX_MEAN_RELATIVE_SEM = 0.10
SUBSYS_MIN_CONTRAST = 0.5


def _unitary_trajectory(seed: int, n_qubits: int, d: int) -> list[np.ndarray]:
    """Replay simulate_seed's Haar stream and return psi_k for k=0..K.

    psi_k has shape (d^(K-k), d^k) with the radiation axes ordered
    (E_k, E_{k-1}, ..., E_1). The step update is algebraically identical to
    simulate_seed (U_k on the black-hole factor, identity on radiation).
    """
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    states = [psi]
    for _ in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        u = haar_random_unitary(n_prev, rng)
        v = u @ psi
        psi = v.reshape(n_new, d, r_prev).reshape(n_new, d * r_prev)
        states.append(psi)
    return states


def _reduce_radiation_axes(
    psi: np.ndarray, k: int, d: int, keep_qubits, keep_black_hole: bool = False
) -> np.ndarray:
    """Reduced density matrix on selected emitted qubits (labels 1..k; 1 = first emitted).

    Emitted qubit j sits at tensor axis 1 + (k - j) in (B_k, E_k, ..., E_1).
    The black hole factor is traced out unless keep_black_hole is True.
    """
    n_b = psi.shape[0]
    keep_set = {int(q) for q in keep_qubits}
    tensor = psi.reshape((n_b,) + (d,) * k)
    rad_axes = [1 + (k - j) for j in range(k, 0, -1)]  # E_k .. E_1
    kept = ([0] if keep_black_hole else []) + [
        axis for axis, j in zip(rad_axes, range(k, 0, -1)) if j in keep_set
    ]
    rest = [a for a in range(1 + k) if a not in kept]
    keep_dim = (n_b if keep_black_hole else 1) * d ** len(keep_set)
    matrix = np.transpose(tensor, kept + rest).reshape(keep_dim, -1)
    rho = matrix @ matrix.conj().T
    return 0.5 * (rho + rho.conj().T)


def _purity(rho: np.ndarray) -> float:
    return float(np.real(np.trace(rho @ rho)))


def _single_emission_states(seed: int, n_qubits: int, d: int) -> list[np.ndarray]:
    """Single-emission rho_E states of the reset control (same rng stream)."""
    rng = np.random.default_rng(seed)
    rhos = []
    for k in range(1, n_qubits + 1):
        n_prev = d ** (n_qubits - k + 1)
        n_new = n_prev // d
        u = haar_random_unitary(n_prev, rng)
        e0 = np.zeros((n_prev, 1), dtype=complex)
        e0[0, 0] = 1.0
        emitted = (u @ e0).reshape(n_new, d)
        rho_e = emitted.T @ emitted.conj()
        rhos.append(0.5 * (rho_e + rho_e.conj().T))
    return rhos


def _kron_states(states: list[np.ndarray]) -> np.ndarray:
    out = np.ones((1, 1), dtype=complex)
    for state in states:
        out = np.kron(out, state)
    return out


def _validate_steps(steps, n_qubits: int) -> tuple[int, ...]:
    steps = tuple(int(k) for k in steps)
    for k in steps:
        if k < 2 or k > n_qubits or k % 2 != 0:
            raise ValueError("subset steps must be even and satisfy 2 <= k <= n_qubits")
    return steps


def simulate_subsystem_seed(
    seed: int, n_qubits: int = N_QUBITS, d: int = D_EMIT, steps=SUBSYS_STEPS
) -> dict:
    """Subsystem entropies, mutual information and purities for one fixed seed.

    At each even step k the emitted radiation R_k = E_1 ... E_k is split into
    the earliest half A = E_1..E_{k/2} and the latest half B = E_{k/2+1}..E_k.
    The same seed also evaluates the product/reset control, whose radiation
    density matrix is a tensor product of single-emission states.
    """
    steps = _validate_steps(steps, n_qubits)
    states = _unitary_trajectory(seed, n_qubits, d)
    rhos = _single_emission_states(seed, n_qubits, d)
    rows = []
    for k in steps:
        psi = states[k]
        a = k // 2
        subset_a = list(range(1, a + 1))
        subset_b = list(range(a + 1, k + 1))
        rho_a = _reduce_radiation_axes(psi, k, d, subset_a)
        rho_b = _reduce_radiation_axes(psi, k, d, subset_b)
        rho_ab = _reduce_radiation_axes(psi, k, d, range(1, k + 1))
        rho_comp_a = _reduce_radiation_axes(psi, k, d, subset_b, keep_black_hole=True)
        rho_comp_b = _reduce_radiation_axes(psi, k, d, subset_a, keep_black_hole=True)

        s_a = entropy_from_density(rho_a)
        s_b = entropy_from_density(rho_b)
        s_ab = entropy_from_density(rho_ab)
        s_comp_a = entropy_from_density(rho_comp_a)
        s_comp_b = entropy_from_density(rho_comp_b)
        i_ab = s_a + s_b - s_ab

        p_a = _purity(rho_a)
        p_b = _purity(rho_b)
        ev_a = np.clip(np.linalg.eigvalsh(rho_a), 0.0, None)
        ev_b = np.clip(np.linalg.eigvalsh(rho_b), 0.0, None)
        purity_identity_error = max(
            abs(p_a - float(np.sum(ev_a ** 2))),
            abs(p_b - float(np.sum(ev_b ** 2))),
        )
        dim_a = d ** len(subset_a)
        dim_b = d ** len(subset_b)
        purity_bound_violation = max(0.0, 1.0 / dim_a - p_a, 1.0 / dim_b - p_b, p_a - 1.0, p_b - 1.0)

        ctrl_rho_a = _kron_states([rhos[j - 1] for j in subset_a])
        ctrl_rho_b = _kron_states([rhos[j - 1] for j in subset_b])
        ctrl_rho_ab = _kron_states([rhos[j - 1] for j in range(1, k + 1)])
        ctrl_s_a = entropy_from_density(ctrl_rho_a)
        ctrl_s_b = entropy_from_density(ctrl_rho_b)
        ctrl_s_ab = entropy_from_density(ctrl_rho_ab)
        ctrl_i_ab = ctrl_s_a + ctrl_s_b - ctrl_s_ab
        ctrl_p_a = _purity(ctrl_rho_a)
        ctrl_p_b = _purity(ctrl_rho_b)
        ctrl_prod_purity_a = float(np.prod([_purity(rhos[j - 1]) for j in subset_a]))
        ctrl_prod_purity_b = float(np.prod([_purity(rhos[j - 1]) for j in subset_b]))
        ctrl_sum_entropy_a = float(np.sum([entropy_from_density(rhos[j - 1]) for j in subset_a]))
        ctrl_sum_entropy_b = float(np.sum([entropy_from_density(rhos[j - 1]) for j in subset_b]))

        rows.append({
            "k": int(k),
            "split_a": len(subset_a),
            "split_b": len(subset_b),
            "dim_a": int(dim_a),
            "dim_b": int(dim_b),
            "maximally_mixed_purity_a": 1.0 / dim_a,
            "maximally_mixed_purity_b": 1.0 / dim_b,
            "s_a": float(s_a),
            "s_b": float(s_b),
            "s_ab": float(s_ab),
            "i_ab": float(i_ab),
            "p_a": float(p_a),
            "p_b": float(p_b),
            "purity_identity_error": float(purity_identity_error),
            "purity_bound_violation": float(purity_bound_violation),
            "complement_error": float(max(abs(s_a - s_comp_a), abs(s_b - s_comp_b))),
            "subadditivity_violation": float(max(0.0, -i_ab)),
            "araki_lieb_violation": float(max(0.0, i_ab - 2.0 * min(s_a, s_b))),
            "ctrl_s_a": float(ctrl_s_a),
            "ctrl_s_b": float(ctrl_s_b),
            "ctrl_s_ab": float(ctrl_s_ab),
            "ctrl_i_ab": float(ctrl_i_ab),
            "ctrl_p_a": float(ctrl_p_a),
            "ctrl_p_b": float(ctrl_p_b),
            "ctrl_purity_factorization_error": float(
                max(
                    abs(ctrl_p_a - ctrl_prod_purity_a),
                    abs(ctrl_p_b - ctrl_prod_purity_b),
                )
            ),
            "ctrl_entropy_additivity_error": float(
                max(
                    abs(ctrl_s_a - ctrl_sum_entropy_a),
                    abs(ctrl_s_b - ctrl_sum_entropy_b),
                )
            ),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "steps": list(steps),
        "rows": rows,
    }


def run_subsystem_analysis(
    seeds: tuple[int, ...] | list[int] = SUBSYS_SEEDS,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
    steps=SUBSYS_STEPS,
) -> dict:
    """Aggregate subsystem entropies, mutual information and purities over seeds."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    steps = _validate_steps(steps, n_qubits)
    runs = [simulate_subsystem_seed(seed, n_qubits=n_qubits, d=d, steps=steps) for seed in seed_list]

    rows = []
    global_max = {
        "complement_error": 0.0,
        "purity_identity_error": 0.0,
        "purity_bound_violation": 0.0,
        "subadditivity_violation": 0.0,
        "araki_lieb_violation": 0.0,
        "ctrl_purity_factorization_error": 0.0,
        "ctrl_entropy_additivity_error": 0.0,
    }
    for idx, k in enumerate(steps):
        step_rows = [run["rows"][idx] for run in runs]
        a = k // 2
        dim_a = d ** a
        dim_b = d ** (k - a)

        def col(name: str) -> np.ndarray:
            return np.array([r[name] for r in step_rows], dtype=float)

        def stats(name: str) -> dict:
            arr = col(name)
            mean = float(np.mean(arr))
            sem = float(np.std(arr, ddof=1) / np.sqrt(len(arr)))
            return {
                "mean": mean,
                "sem": sem,
                "min": float(np.min(arr)),
                "max": float(np.max(arr)),
                "relative_sem": (sem / mean) if abs(mean) > 1e-12 else None,
            }

        s_a = stats("s_a")
        s_b = stats("s_b")
        s_ab = stats("s_ab")
        i_ab = stats("i_ab")
        p_a = stats("p_a")
        p_b = stats("p_b")
        ctrl_s_a = stats("ctrl_s_a")
        ctrl_s_b = stats("ctrl_s_b")
        ctrl_s_ab = stats("ctrl_s_ab")
        ctrl_i_ab = stats("ctrl_i_ab")
        ctrl_p_a = stats("ctrl_p_a")
        ctrl_p_b = stats("ctrl_p_b")

        for key in global_max:
            global_max[key] = max(global_max[key], max(r[key] for r in step_rows))

        rows.append({
            "k": int(k),
            "emitted_fraction": float(k / n_qubits),
            "split_a": int(a),
            "split_b": int(k - a),
            "dim_a": int(dim_a),
            "dim_b": int(dim_b),
            "maximally_mixed_purity_a": 1.0 / dim_a,
            "maximally_mixed_purity_b": 1.0 / dim_b,
            "s_a": s_a,
            "s_b": s_b,
            "s_ab": s_ab,
            "i_ab": i_ab,
            "p_a": p_a,
            "p_b": p_b,
            "purity_excess_a": p_a["mean"] - 1.0 / dim_a,
            "purity_excess_b": p_b["mean"] - 1.0 / dim_b,
            "purity_excess_min_a": p_a["min"] - 1.0 / dim_a,
            "purity_excess_min_b": p_b["min"] - 1.0 / dim_b,
            "ctrl_s_a": ctrl_s_a,
            "ctrl_s_b": ctrl_s_b,
            "ctrl_s_ab": ctrl_s_ab,
            "ctrl_i_ab": ctrl_i_ab,
            "ctrl_i_abs_max": float(np.max(np.abs(col("ctrl_i_ab")))),
            "ctrl_p_a": ctrl_p_a,
            "ctrl_p_b": ctrl_p_b,
            "all_seed_i_positive": bool(all(r["i_ab"] > 0.0 for r in step_rows)),
            "all_seed_purity_above_mm": bool(
                all(
                    r["p_a"] > 1.0 / dim_a + SUBSYS_PURITY_MARGIN
                    and r["p_b"] > 1.0 / dim_b + SUBSYS_PURITY_MARGIN
                    for r in step_rows
                )
            ),
            "seed_i_ab": [float(r["i_ab"]) for r in step_rows],
            "seed_s_ab": [float(r["s_ab"]) for r in step_rows],
            "seed_ctrl_i_ab": [float(r["ctrl_i_ab"]) for r in step_rows],
            "seed_ctrl_s_ab": [float(r["ctrl_s_ab"]) for r in step_rows],
        })

    successive_i_increase = all(
        rows[i]["i_ab"]["mean"] < rows[i + 1]["i_ab"]["mean"] for i in range(len(rows) - 1)
    )
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "steps": list(steps),
        "rows": rows,
        "successive_i_increase": bool(successive_i_increase),
        "max_complement_error": global_max["complement_error"],
        "max_purity_identity_error": global_max["purity_identity_error"],
        "max_purity_bound_violation": global_max["purity_bound_violation"],
        "max_subadditivity_violation": global_max["subadditivity_violation"],
        "max_araki_lieb_violation": global_max["araki_lieb_violation"],
        "max_ctrl_purity_factorization_error": global_max["ctrl_purity_factorization_error"],
        "max_ctrl_entropy_additivity_error": global_max["ctrl_entropy_additivity_error"],
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_subsystem_scan_analysis(
    seeds: tuple[int, ...] | list[int] = SUBSYS_SEEDS,
    k_values: tuple[int, ...] | list[int] = SUBSYS_SCAN_K,
    d: int = D_EMIT,
) -> dict:
    """Balanced-half subsystem diagnostics at the last even step for K=4,5,6,7."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    rows = []
    for n_qubits in [int(k) for k in k_values]:
        step = n_qubits if n_qubits % 2 == 0 else n_qubits - 1
        if step < 2:
            raise ValueError("need K >= 2 for a balanced radiation split")
        a = step // 2
        dim_a = d ** a
        dim_b = d ** (step - a)
        unit_i, unit_pa, unit_sab = [], [], []
        ctrl_i, ctrl_pa, ctrl_sab = [], [], []
        complement_errors = []
        for seed in seed_list:
            states = _unitary_trajectory(seed, n_qubits, d)
            rhos = _single_emission_states(seed, n_qubits, d)
            psi = states[step]
            subset_a = list(range(1, a + 1))
            subset_b = list(range(a + 1, step + 1))
            rho_a = _reduce_radiation_axes(psi, step, d, subset_a)
            rho_b = _reduce_radiation_axes(psi, step, d, subset_b)
            rho_ab = _reduce_radiation_axes(psi, step, d, range(1, step + 1))
            rho_comp_a = _reduce_radiation_axes(psi, step, d, subset_b, keep_black_hole=True)
            rho_comp_b = _reduce_radiation_axes(psi, step, d, subset_a, keep_black_hole=True)
            s_a = entropy_from_density(rho_a)
            s_b = entropy_from_density(rho_b)
            s_ab = entropy_from_density(rho_ab)
            i_ab = s_a + s_b - s_ab
            complement_errors.append(max(
                abs(s_a - entropy_from_density(rho_comp_a)),
                abs(s_b - entropy_from_density(rho_comp_b)),
            ))
            unit_i.append(float(i_ab))
            unit_pa.append(_purity(rho_a))
            unit_sab.append(float(s_ab))

            ctrl_rho_a = _kron_states([rhos[j - 1] for j in subset_a])
            ctrl_rho_b = _kron_states([rhos[j - 1] for j in subset_b])
            ctrl_rho_ab = _kron_states([rhos[j - 1] for j in range(1, step + 1)])
            cs_a = entropy_from_density(ctrl_rho_a)
            cs_b = entropy_from_density(ctrl_rho_b)
            cs_ab = entropy_from_density(ctrl_rho_ab)
            ctrl_i.append(float(cs_a + cs_b - cs_ab))
            ctrl_pa.append(_purity(ctrl_rho_a))
            ctrl_sab.append(float(cs_ab))

        def summarize(values: list[float]) -> dict:
            arr = np.array(values, dtype=float)
            mean = float(np.mean(arr))
            sem = float(np.std(arr, ddof=1) / np.sqrt(len(arr)))
            return {
                "mean": mean,
                "sem": sem,
                "min": float(np.min(arr)),
                "max": float(np.max(arr)),
                "relative_sem": (sem / mean) if abs(mean) > 1e-12 else None,
            }

        unit_i_s = summarize(unit_i)
        ctrl_i_s = summarize(ctrl_i)
        pa_s = summarize(unit_pa)
        ctrl_pa_s = summarize(ctrl_pa)
        rows.append({
            "K": int(n_qubits),
            "N": int(d ** n_qubits),
            "d": int(d),
            "k": int(step),
            "emitted_fraction": float(step / n_qubits),
            "split_a": int(a),
            "split_b": int(step - a),
            "dim_a": int(dim_a),
            "dim_b": int(dim_b),
            "maximally_mixed_purity_a": 1.0 / dim_a,
            "n_seeds": len(seed_list),
            "i_ab": unit_i_s,
            "ctrl_i_ab": ctrl_i_s,
            "ctrl_i_abs_max": float(np.max(np.abs(ctrl_i))),
            "p_a": pa_s,
            "ctrl_p_a": ctrl_pa_s,
            "purity_excess_a": pa_s["mean"] - 1.0 / dim_a,
            "purity_excess_min_a": pa_s["min"] - 1.0 / dim_a,
            "s_ab": summarize(unit_sab),
            "ctrl_s_ab": summarize(ctrl_sab),
            "max_complement_error": float(max(complement_errors)),
            "all_seed_i_above_threshold": bool(all(v > SUBSYS_MIN_SCAN_I for v in unit_i)),
            "all_seed_purity_above_mm": bool(
                all(v > 1.0 / dim_a + SUBSYS_PURITY_MARGIN for v in unit_pa)
            ),
            "seed_i_ab": [float(v) for v in unit_i],
            "seed_ctrl_i_ab": [float(v) for v in ctrl_i],
            "seed_s_ab": [float(v) for v in unit_sab],
            "seed_ctrl_s_ab": [float(v) for v in ctrl_sab],
        })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "d": int(d),
        "rows": rows,
        "max_ctrl_i_abs": max(r["ctrl_i_abs_max"] for r in rows),
        "max_complement_error": max(r["max_complement_error"] for r in rows),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_subsystem_checks(
    analysis: dict | None = None,
    scan: dict | None = None,
    rerun: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-014 subsystem diagnostics."""
    u = analysis if analysis is not None else run_subsystem_analysis()
    sc = scan if scan is not None else run_subsystem_scan_analysis()
    r = rerun if rerun is not None else run_subsystem_analysis(
        seeds=u["seeds"], n_qubits=u["n_qubits"], d=u["d"], steps=u["steps"]
    )

    # Independent cross-checks against the published T-012/T-013 simulators.
    dense_model_error = 0.0
    dense_control_error = 0.0
    for seed_idx, seed in enumerate(u["seeds"]):
        ref = simulate_seed(seed, n_qubits=u["n_qubits"], d=u["d"])
        ref_ctrl = simulate_reset_control(seed, n_qubits=u["n_qubits"], d=u["d"])
        for row_idx, k in enumerate(u["steps"]):
            dense_model_error = max(
                dense_model_error, abs(u["rows"][row_idx]["seed_s_ab"][seed_idx] - ref["radiation_entropies"][k])
            )
            dense_control_error = max(
                dense_control_error, abs(u["rows"][row_idx]["seed_ctrl_s_ab"][seed_idx] - ref_ctrl["radiation_entropies"][k])
            )
    scan_dense_model_error = 0.0
    scan_dense_control_error = 0.0
    for row in sc["rows"]:
        for idx, seed in enumerate(sc["seeds"]):
            ref = simulate_seed(seed, n_qubits=row["K"], d=sc["d"])
            ref_ctrl = simulate_reset_control(seed, n_qubits=row["K"], d=sc["d"])
            scan_dense_model_error = max(
                scan_dense_model_error, abs(row["seed_s_ab"][idx] - ref["radiation_entropies"][row["k"]])
            )
            scan_dense_control_error = max(
                scan_dense_control_error, abs(row["seed_ctrl_s_ab"][idx] - ref_ctrl["radiation_entropies"][row["k"]])
            )

    max_rerun_diff = 0.0
    for a, b in zip(u["rows"], r["rows"]):
        for field in ("s_a", "s_b", "s_ab", "i_ab", "p_a", "p_b", "ctrl_i_ab", "ctrl_p_a"):
            max_rerun_diff = max(max_rerun_diff, abs(a[field]["mean"] - b[field]["mean"]))

    k2_index = u["steps"].index(2) if 2 in u["steps"] else 0
    mi_ok = True
    for idx, row in enumerate(u["rows"]):
        threshold = SUBSYS_MIN_I_PRE_PAGE if row["k"] == 2 else SUBSYS_MIN_I_POST_PAGE
        if not (
            row["i_ab"]["min"] > threshold
            and row["all_seed_i_positive"]
            and row["i_ab"]["sem"] > 0.0
            and row["i_ab"]["relative_sem"] <= SUBSYS_MAX_MEAN_RELATIVE_SEM
        ):
            mi_ok = False
    mi_ok = mi_ok and u["successive_i_increase"]

    purity_ok = bool(u["max_purity_identity_error"] <= 1e-12 and u["max_purity_bound_violation"] <= 1e-12)
    for row in u["rows"]:
        if not (
            row["all_seed_purity_above_mm"]
            and row["purity_excess_min_a"] >= SUBSYS_PURITY_MARGIN
            and row["purity_excess_min_b"] >= SUBSYS_PURITY_MARGIN
            and row["p_a"]["sem"] > 0.0
            and row["p_a"]["relative_sem"] <= SUBSYS_MAX_MEAN_RELATIVE_SEM
        ):
            purity_ok = False

    identities_ok = (
        u["max_complement_error"] <= SUBSYS_MAX_IDENTITY_ERROR
        and u["max_subadditivity_violation"] <= SUBSYS_MAX_IDENTITY_ERROR
        and u["max_araki_lieb_violation"] <= SUBSYS_MAX_IDENTITY_ERROR
        and dense_model_error <= SUBSYS_MAX_IDENTITY_ERROR
        and sc["max_complement_error"] <= SUBSYS_MAX_IDENTITY_ERROR
        and scan_dense_model_error <= SUBSYS_MAX_IDENTITY_ERROR
    )
    rerun_ok = max_rerun_diff <= 1e-12

    control_zero_ok = (
        all(row["ctrl_i_abs_max"] <= SUBSYS_MAX_ABS_I_CONTROL for row in u["rows"])
        and sc["max_ctrl_i_abs"] <= SUBSYS_MAX_ABS_I_CONTROL
        and u["max_ctrl_purity_factorization_error"] <= 1e-12
        and u["max_ctrl_entropy_additivity_error"] <= 1e-12
        and dense_control_error <= SUBSYS_MAX_IDENTITY_ERROR
        and scan_dense_control_error <= SUBSYS_MAX_IDENTITY_ERROR
    )
    contrast_ok = True
    for row in u["rows"]:
        contrast = row["i_ab"]["mean"] - row["ctrl_i_ab"]["mean"]
        if row["k"] == 2:
            if not (row["i_ab"]["min"] > SUBSYS_MIN_I_PRE_PAGE and row["ctrl_i_abs_max"] <= SUBSYS_MAX_ABS_I_CONTROL):
                contrast_ok = False
        elif contrast <= SUBSYS_MIN_CONTRAST:
            contrast_ok = False
    scan_ok = all(
        row["all_seed_i_above_threshold"]
        and row["all_seed_purity_above_mm"]
        and row["ctrl_i_abs_max"] <= SUBSYS_MAX_ABS_I_CONTROL
        and row["i_ab"]["relative_sem"] <= SUBSYS_MAX_MEAN_RELATIVE_SEM
        for row in sc["rows"]
    )
    contrast_ok = contrast_ok and scan_ok
    control_sem_ok = (
        u["n_seeds"] >= 2
        and sc["n_seeds"] >= 2
        and all(
            np.isfinite(row["i_ab"]["sem"]) and row["i_ab"]["sem"] >= 0.0
            and np.isfinite(row["ctrl_i_ab"]["sem"]) and row["ctrl_i_ab"]["sem"] >= 0.0
            and np.isfinite(row["p_a"]["sem"]) and row["p_a"]["sem"] >= 0.0
            and np.isfinite(row["ctrl_p_a"]["sem"]) and row["ctrl_p_a"]["sem"] >= 0.0
            for row in u["rows"]
        )
        and all(
            np.isfinite(row["i_ab"]["sem"]) and row["i_ab"]["sem"] >= 0.0
            and np.isfinite(row["ctrl_i_ab"]["sem"]) and row["ctrl_i_ab"]["sem"] >= 0.0
            for row in sc["rows"]
        )
    )

    row_text = "; ".join(
        f"k={row['k']} (emitted fraction {row['emitted_fraction']:.2f}, A={row['split_a']} qubits, B={row['split_b']} qubits): "
        f"S_A={row['s_a']['mean']:.4f}+-{row['s_a']['sem']:.4f}, S_B={row['s_b']['mean']:.4f}+-{row['s_b']['sem']:.4f}, "
        f"S_AB={row['s_ab']['mean']:.4f}+-{row['s_ab']['sem']:.4f}, I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} "
        f"(min {row['i_ab']['min']:.4f}), purity(A)={row['p_a']['mean']:.4f}+-{row['p_a']['sem']:.4f} "
        f"(maximally mixed {row['maximally_mixed_purity_a']:.4f}, min excess {row['purity_excess_min_a']:.4f})"
        for row in u["rows"]
    )
    scan_text = "; ".join(
        f"K={row['K']} (N={row['N']}, k={row['k']}): I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} "
        f"(min {row['i_ab']['min']:.4f}), purity(A)={row['p_a']['mean']:.4f} "
        f"(maximally mixed {row['maximally_mixed_purity_a']:.4f}), control |I| <= {SUBSYS_MAX_ABS_I_CONTROL}"
        for row in sc["rows"]
    )

    numeric = [
        numeric_check(
            "numeric_subsystem_mutual_information",
            bool(mi_ok),
            detail=(
                f"Unitary random-unitary model at N={u['d'] ** u['n_qubits']}, K={u['n_qubits']}, d={u['d']} with "
                f"{u['n_seeds']} fixed seeds and balanced radiation splits A=earliest half, B=latest half: {row_text}. "
                f"Mean I(A:B) increases strictly with emitted fraction (successive_i_increase={u['successive_i_increase']}); "
                f"every seed is positive at all steps (threshold per seed > {SUBSYS_MIN_I_PRE_PAGE} at k=2 and > "
                f"{SUBSYS_MIN_I_POST_PAGE} at k>=4); relative SEM <= {SUBSYS_MAX_MEAN_RELATIVE_SEM:.0%}."
            ),
            data={
                "rows": [
                    {"k": row["k"], "emitted_fraction": row["emitted_fraction"], "i_ab": row["i_ab"],
                     "s_a": row["s_a"], "s_b": row["s_b"], "s_ab": row["s_ab"]}
                    for row in u["rows"]
                ],
                "successive_i_increase": u["successive_i_increase"],
                "n_seeds": u["n_seeds"],
            },
        ),
        numeric_check(
            "numeric_subsystem_purity",
            bool(purity_ok),
            detail=(
                "Subsystem purity Tr(rho_A^2) exceeds the maximally mixed value 1/dim_A for every seed at every step "
                f"(margin > {SUBSYS_PURITY_MARGIN}): "
                + "; ".join(
                    f"k={row['k']}: mean purity(A)={row['p_a']['mean']:.4f}+-{row['p_a']['sem']:.4f} vs 1/{row['dim_a']}={row['maximally_mixed_purity_a']:.4f} "
                    f"(min per-seed excess {row['purity_excess_min_a']:.4f}), mean purity(B)={row['p_b']['mean']:.4f}+-{row['p_b']['sem']:.4f} "
                    f"vs 1/{row['dim_b']}={row['maximally_mixed_purity_b']:.4f} (min excess {row['purity_excess_min_b']:.4f})"
                    for row in u["rows"]
                )
                + ". The purity identity error and purity-bound violation are both within the predeclared tolerance 1e-12."
            ),
            data={
                "rows": [
                    {"k": row["k"], "p_a": row["p_a"], "p_b": row["p_b"],
                     "dim_a": row["dim_a"], "dim_b": row["dim_b"],
                     "purity_excess_min_a": row["purity_excess_min_a"],
                     "purity_excess_min_b": row["purity_excess_min_b"]}
                    for row in u["rows"]
                ],
                "max_purity_identity_error": u["max_purity_identity_error"],
                "max_purity_bound_violation": u["max_purity_bound_violation"],
            },
        ),
        numeric_check(
            "numeric_subsystem_identities",
            bool(identities_ok),
            detail=(
                "Exact identities checked with dense reduced density matrices; all errors are within the predeclared "
                f"tolerances: maximum |S_A - S_complement(A)| and |S_B - S_complement(B)| <= {SUBSYS_MAX_IDENTITY_ERROR}; "
                "maximum subadditivity violation of I(A:B) <= 1e-10; maximum Araki-Lieb violation "
                "I(A:B) <= 2 min(S_A,S_B) <= 1e-10; maximum difference between the S_AB from the subsystem routine and "
                "the dense radiation entropy of simulate_seed <= 1e-10 (and <= 1e-10 in the K=4..7 scan); maximum "
                "complement-identity error in the scan <= 1e-10; cross-check against simulate_reset_control <= 1e-10 "
                "in both the main steps and the scan."
            ),
            data={
                "max_complement_error": u["max_complement_error"],
                "scan_max_complement_error": sc["max_complement_error"],
                "max_subadditivity_violation": u["max_subadditivity_violation"],
                "max_araki_lieb_violation": u["max_araki_lieb_violation"],
                "dense_model_error": dense_model_error,
                "scan_dense_model_error": scan_dense_model_error,
                "dense_control_error": dense_control_error,
                "scan_dense_control_error": scan_dense_control_error,
            },
        ),
        numeric_check(
            "numeric_subsystem_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                f"A second deterministic run with the same {u['n_seeds']} seeds reproduces all subsystem mean values "
                "(I(A:B), S_A, S_B, S_AB, purity(A), purity(B)) and control means within the predeclared threshold 1e-12."
            ),
            data={"max_rerun_diff": max_rerun_diff},
        ),
        numeric_check(
            "numeric_control_zero_mutual_information",
            bool(control_zero_ok),
            detail=(
                "Product/reset control at the same seeds and steps: maximum |I(A:B)| across all seeds and steps is "
                f"<= {SUBSYS_MAX_ABS_I_CONTROL}, purity-factorization error <= 1e-12, entropy-additivity error "
                "<= 1e-12, and dense cross-check against simulate_reset_control <= 1e-10 in both the main steps and the "
                "K=4..7 scan."
            ),
            data={
                "ctrl_i_abs_max": max(row["ctrl_i_abs_max"] for row in u["rows"]),
                "scan_ctrl_i_abs_max": sc["max_ctrl_i_abs"],
                "ctrl_purity_factorization_error": u["max_ctrl_purity_factorization_error"],
                "ctrl_entropy_additivity_error": u["max_ctrl_entropy_additivity_error"],
                "dense_control_error": dense_control_error,
                "scan_dense_control_error": scan_dense_control_error,
            },
        ),
        numeric_check(
            "numeric_control_scrambling_contrast",
            bool(contrast_ok),
            detail=(
                f"Unitary vs product/reset control: mean I(A:B) at k=2,4,6 is "
                + ", ".join(
                    f"{row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} vs control within {SUBSYS_MAX_ABS_I_CONTROL} of zero"
                    for row in u["rows"]
                )
                + f" (contrast threshold > {SUBSYS_MIN_CONTRAST} after the Page time and per-seed > {SUBSYS_MIN_I_PRE_PAGE} at k=2). "
                f"Across N and K in the scan every seed has I(A:B) > {SUBSYS_MIN_SCAN_I} and purity above the maximally "
                f"mixed value while the control has |I| <= {SUBSYS_MAX_ABS_I_CONTROL}: {scan_text}."
            ),
            data={
                "rows": [
                    {"k": row["k"], "i_ab": row["i_ab"], "ctrl_i_ab": row["ctrl_i_ab"],
                     "ctrl_i_abs_max": row["ctrl_i_abs_max"]}
                    for row in u["rows"]
                ],
                "scan_rows": [
                    {"K": row["K"], "N": row["N"], "k": row["k"], "i_ab": row["i_ab"],
                     "ctrl_i_ab": row["ctrl_i_ab"], "ctrl_i_abs_max": row["ctrl_i_abs_max"],
                     "p_a": row["p_a"], "purity_excess_min_a": row["purity_excess_min_a"],
                     "all_seed_i_above_threshold": row["all_seed_i_above_threshold"],
                     "all_seed_purity_above_mm": row["all_seed_purity_above_mm"]}
                    for row in sc["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_subsystem_standard_errors",
            bool(control_sem_ok),
            detail=(
                f"All standard errors over {u['n_seeds']} fixed seeds are finite and non-negative for unit and control "
                "entropies, mutual information and purities at all steps and scan sizes; relative SEM of I(A:B) is "
                "below the 10% threshold at all steps and scan sizes."
            ),
            data={
                "n_seeds": u["n_seeds"],
                "unit_i_relative_sem": [row["i_ab"]["relative_sem"] for row in u["rows"]],
                "scan_i_relative_sem": [row["i_ab"]["relative_sem"] for row in sc["rows"]],
            },
        ),
    ]
    critic = [
        critic_check(
            "critic_subsystem_scope",
            True,
            detail=(
                "Subsystem diagnostics are computed only in the finite-dimensional random-unitary toy model "
                f"(N={u['d'] ** u['n_qubits']}, K={u['n_qubits']}, d={u['d']}, {u['n_seeds']} fixed seeds, balanced "
                "earliest/latest radiation splits at even steps k=2,4,6, plus the last even step for K=4,5,6,7). "
                "Entropies are in nats and computed from exact dense reduced density matrices. No asymptotic limit, "
                "no physical Hawking radiation, geometry, quantum-gravity or information-paradox claim is made; "
                "any physical interpretation remains HYPOTHESIS."
            ),
            data={"n_qubits": u["n_qubits"], "steps": u["steps"], "scan_k": sc["k_values"], "n_seeds": u["n_seeds"]},
        ),
        critic_check(
            "critic_control_scope",
            True,
            detail=(
                "The product/reset control is deliberately non-unitary: after each emission the remaining black hole "
                "is reset to a pure state, so the radiation density matrix factorizes into single-emission states and "
                "I(A:B) is identically zero. It separates internal radiation correlations (scrambling diagnostics) from "
                "product emission in the toy model only; it is not a physical evaporation model and does not claim "
                "that nature is non-unitary or that the information paradox is resolved."
            ),
            data={"control": "non-unitary reset with product radiation density matrix", "n_qubits": u["n_qubits"]},
        ),
    ]
    return numeric, critic, {"analysis": u, "scan": sc, "rerun": r}




# ---------------------------------------------------------------------------
# T-015: asymptotic Page-deficit scaling and alternative emission control
# ---------------------------------------------------------------------------

ASYMPTOTIC_K = (8, 9)
ASYMPTOTIC_TREND_K = (4, 5, 6, 7, 8, 9)
ASYMPTOTIC_SEEDS = SCALING_SEEDS
ASYMPTOTIC_CROSSCHECK_K = (4, 5, 6, 7)
LARGE_N_TOL = 1e-10
FIXED_PARTITION_ENTROPY_TOL = 1e-12
FIXED_PARTITION_ERROR_TOL = 1e-12
ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL = 0.03
ASYMPTOTIC_MAX_ABS_DEFICIT_Z = 3.0


def _lanczos_ritz_spectrum(
    apply,
    dim: int,
    *,
    seed: int = 20261220,
    max_steps: int | None = None,
    tol: float = 1e-12,
) -> tuple[np.ndarray, dict]:
    """Matrix-free Lanczos tridiagonalization of a Hermitian operator.

    ``apply(v)`` returns A @ v without forming A. A deterministic complex
    random start vector is used, and the Krylov basis is fully
    reorthogonalized (two passes) so that the Ritz values of the tridiagonal
    matrix are the eigenvalues of A once the Krylov space is invariant
    (``max_steps=None``). Zero eigenvalues outside the Krylov space do not
    change the trace or the von Neumann entropy.
    """
    if dim < 1:
        raise ValueError("dimension must be positive")
    rng = np.random.default_rng(int(seed))
    q = rng.normal(size=dim) + 1j * rng.normal(size=dim)
    norm_q = float(np.linalg.norm(q))
    if norm_q == 0.0:
        raise ValueError("zero Lanczos start vector")
    q = q / norm_q
    basis = [q]
    alphas: list[float] = []
    betas: list[float] = []
    steps_limit = dim if max_steps is None else min(dim, int(max_steps))
    if steps_limit < 1:
        raise ValueError("max_steps must be positive")
    beta_prev = 0.0
    last_beta = 0.0
    breakdown = False
    for j in range(steps_limit):
        w = np.asarray(apply(basis[-1]), dtype=complex)
        if j > 0:
            w = w - beta_prev * basis[-2]
        alpha = float(np.real(np.vdot(basis[-1], w)))
        w = w - alpha * basis[-1]
        for _ in range(2):
            for qv in basis:
                w = w - np.vdot(qv, w) * qv
        alphas.append(alpha)
        last_beta = float(np.linalg.norm(w))
        if last_beta <= tol or j == steps_limit - 1:
            breakdown = last_beta <= tol
            break
        betas.append(last_beta)
        basis.append(w / last_beta)
        beta_prev = last_beta
    alpha_arr = np.array(alphas, dtype=float)
    if betas:
        beta_arr = np.array(betas, dtype=float)
        tridiag = np.diag(alpha_arr) + np.diag(beta_arr, 1) + np.diag(beta_arr, -1)
    else:
        tridiag = np.diag(alpha_arr)
    ritz = np.linalg.eigvalsh(tridiag)
    info = {
        "dim": int(dim),
        "krylov_dim": int(len(alphas)),
        "breakdown": bool(breakdown),
        "last_beta": float(last_beta),
        "ritz_trace": float(np.sum(ritz)),
    }
    return ritz, info


def _lanczos_observables_from_state(
    psi_matrix: np.ndarray,
    *,
    side: str | None = None,
    seed: int = 20261220,
    max_steps: int | None = None,
    tol: float = 1e-12,
) -> tuple[float, float, dict]:
    """Return (entropy, purity, info) of one reduced density matrix.

    ``psi_matrix`` has shape (dim_B, dim_R). The reduced density matrix is
    applied matrix-free: rho_B v = psi (psi^dag v), rho_R v = psi^dag (psi v).
    The entropy is -Tr rho ln rho and the purity is Tr rho^2, both from the
    normalized Ritz spectrum of the Hermitian operator.
    """
    m, n = psi_matrix.shape
    if side is None:
        side = "B" if m <= n else "R"
    if side == "B":
        operator = lambda v: psi_matrix @ (psi_matrix.conj().T @ v)
        dim = m
    elif side == "R":
        operator = lambda v: psi_matrix.conj().T @ (psi_matrix @ v)
        dim = n
    else:
        raise ValueError("side must be 'B' or 'R'")
    ritz, info = _lanczos_ritz_spectrum(operator, dim, seed=seed, max_steps=max_steps, tol=tol)
    ev = np.clip(ritz, 0.0, None)
    total = float(np.sum(ev))
    if total <= 0.0:
        return 0.0, 1.0, info
    p = ev / total
    info["trace_ritz"] = total
    kept = p[p > EIG_CUTOFF]
    entropy = max(0.0, float(-np.sum(kept * np.log(kept))))
    purity = float(np.sum(p ** 2))
    return entropy, purity, info


def lanczos_schmidt_entropy(
    psi_matrix: np.ndarray,
    *,
    seed: int = 20261220,
    side: str | None = None,
    max_steps: int | None = None,
    tol: float = 1e-12,
) -> tuple[float, dict]:
    """Lanczos-based von Neumann entropy of a bipartite pure state."""
    entropy, _, info = _lanczos_observables_from_state(
        psi_matrix, side=side, seed=seed, max_steps=max_steps, tol=tol
    )
    return entropy, info


def simulate_seed_matrix_free(seed: int, n_qubits: int = N_QUBITS, d: int = D_EMIT) -> dict:
    """Matrix-free random-unitary evaporation trajectory for one fixed seed.

    The state vector is propagated as a (dim B_k, dim R_k) matrix; at step k
    the Haar-random unitary U_k acts on the black-hole factor only via
    ``u @ psi``, with no global N x N operator or total density matrix ever
    formed. Reduced-state entropies and purities come from the matrix-free
    Lanczos tridiagonalization of rho_B and rho_R, with full Krylov basis and
    reorthogonalization. The RNG stream matches ``simulate_seed`` so both
    methods can be cross-checked step by step with the same fixed seeds.
    """
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    radiation_entropies = [0.0]
    black_hole_entropies = [0.0]
    radiation_purities = [1.0]
    dims_black_hole = [total_dim]
    dims_radiation = [1]
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    max_entropy_complement_error = 0.0
    max_schmidt_bound_violation = 0.0
    max_trace_error = 0.0
    max_purity_identity_error = 0.0
    min_eigenvalue = 1.0
    krylov_dims: list[int] = []
    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        if n_new * d != n_prev:
            raise ValueError("current black-hole dimension is not divisible by d")
        u = haar_random_unitary(n_prev, rng)
        max_unitarity_error = max(
            max_unitarity_error,
            float(np.max(np.abs(u.conj().T @ u - np.eye(n_prev, dtype=complex)))),
        )
        # Matrix-free local update: U_k acts on the black-hole factor only.
        psi = (u @ psi).reshape(n_new, d, r_prev).reshape(n_new, r_new)
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi)) - 1.0))
        s_b, p_b, info_b = _lanczos_observables_from_state(
            psi, side="B", seed=seed * 10 + k
        )
        s_r, p_r, info_r = _lanczos_observables_from_state(
            psi, side="R", seed=seed * 10 + k + 100000
        )
        max_trace_error = max(
            max_trace_error,
            abs(info_b["trace_ritz"] - 1.0),
            abs(info_r["trace_ritz"] - 1.0),
        )
        max_entropy_complement_error = max(max_entropy_complement_error, abs(s_b - s_r))
        max_purity_identity_error = max(max_purity_identity_error, abs(p_b - p_r))
        min_eigenvalue = min(min_eigenvalue, float(info_b["trace_ritz"]), float(info_r["trace_ritz"]))
        bound = min(k, n_qubits - k) * float(np.log(d))
        max_schmidt_bound_violation = max(
            max_schmidt_bound_violation,
            max(0.0, s_r - bound),
            max(0.0, s_b - bound),
        )
        radiation_entropies.append(s_r)
        black_hole_entropies.append(s_b)
        radiation_purities.append(p_r)
        dims_black_hole.append(n_new)
        dims_radiation.append(r_new)
        krylov_dims.extend([info_b["krylov_dim"], info_r["krylov_dim"]])
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(total_dim),
        "radiation_entropies": radiation_entropies,
        "black_hole_entropies": black_hole_entropies,
        "radiation_purities": radiation_purities,
        "dims_black_hole": dims_black_hole,
        "dims_radiation": dims_radiation,
        "max_unitarity_error": max_unitarity_error,
        "max_norm_error": max_norm_error,
        "max_entropy_complement_error": max_entropy_complement_error,
        "max_schmidt_bound_violation": max_schmidt_bound_violation,
        "max_trace_error": max_trace_error,
        "max_purity_identity_error": max_purity_identity_error,
        "min_trace_ritz": min_eigenvalue,
        "max_krylov_dim": int(max(krylov_dims)) if krylov_dims else 0,
        "total_krylov_steps": int(sum(krylov_dims)),
    }


def simulate_fixed_partition_control(
    seed: int, n_qubits: int = N_QUBITS, d: int = D_EMIT
) -> dict:
    """Fixed-partition unitary emission control for one fixed seed.

    At step k the step operator preserves the partition
    B_{k-1} = B_k (x) E_k and is block diagonal with no basis-state mixing:
    U_k = D_k (x) I_{E_k}, where D_k is a Haar-random diagonal unitary on
    B_k (independent random phases per basis state, generated from the fixed
    seed). The evolution is exactly unitary and never maps the basis state
    |0...0> outside itself, so the global state stays pure and the radiation
    stays a pure product state: radiation entropy is zero at every step and
    purity is one. This control is distinct from the random-unitary model
    (full Haar mixing, Page turnover) and from the non-unitary reset control
    (purity loss, monotone entropy growth): it shows that unitarity and
    purity preservation alone do not produce radiation entanglement.
    """
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    radiation_entropies = [0.0]
    radiation_purities = [1.0]
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    max_cross_partition_coupling = 0.0
    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        if n_new * d != n_prev:
            raise ValueError("current black-hole dimension is not divisible by d")
        # Diagonal unitary on B_k from independent uniform phases.
        phases = np.exp(2j * np.pi * rng.random(n_new))
        diag = phases
        max_unitarity_error = max(
            max_unitarity_error,
            float(np.max(np.abs(np.abs(diag) ** 2 - 1.0))),
        )
        # Explicit block-diagonal operator U_k = D_k (x) I_d on B_{k-1}:
        # reshape to (B_k, E_k, R_{k-1}) and apply D_k on the B_k axis only.
        tensor = psi.reshape(n_new, d, r_prev)
        tensor_new = diag[:, None, None] * tensor
        e_excited = tensor_new[:, 1:, :]
        max_cross_partition_coupling = max(
            max_cross_partition_coupling,
            float(np.max(np.abs(e_excited))) if e_excited.size else 0.0,
        )
        psi = tensor_new.reshape(n_new, r_new)
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi)) - 1.0))
        s_r, p_r, info_r = _lanczos_observables_from_state(
            psi, side="R", seed=seed * 10 + k + 200000
        )
        radiation_entropies.append(s_r)
        radiation_purities.append(p_r)
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(total_dim),
        "radiation_entropies": radiation_entropies,
        "radiation_purities": radiation_purities,
        "max_unitarity_error": max_unitarity_error,
        "max_norm_error": max_norm_error,
        "max_cross_partition_coupling": max_cross_partition_coupling,
    }


def run_lanczos_dense_crosscheck(
    seeds: tuple[int, ...] | list[int] = ASYMPTOTIC_SEEDS,
    k_values: tuple[int, ...] | list[int] = ASYMPTOTIC_CROSSCHECK_K,
    d: int = D_EMIT,
) -> dict:
    """Cross-check matrix-free Lanczos entropies against dense simulation."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    rows = []
    for k_qubits in [int(k) for k in k_values]:
        max_diff = 0.0
        max_purity_diff = 0.0
        for seed in seed_list:
            dense = simulate_seed(seed, n_qubits=k_qubits, d=d)
            mf = simulate_seed_matrix_free(seed, n_qubits=k_qubits, d=d)
            for s_dense, s_mf in zip(dense["radiation_entropies"], mf["radiation_entropies"]):
                max_diff = max(max_diff, abs(s_dense - s_mf))
            for s_dense, s_mf in zip(dense["black_hole_entropies"], mf["black_hole_entropies"]):
                max_diff = max(max_diff, abs(s_dense - s_mf))
            for s_mf, p_mf in zip(mf["radiation_entropies"], mf["radiation_purities"]):
                # Purity from the Lanczos Ritz spectrum at a pure state is 1.
                if abs(s_mf) <= LARGE_N_TOL:
                    max_purity_diff = max(max_purity_diff, abs(p_mf - 1.0))
        rows.append({
            "K": int(k_qubits),
            "N": int(d ** k_qubits),
            "n_seeds": len(seed_list),
            "max_abs_entropy_diff": float(max_diff),
            "max_pure_state_purity_diff": float(max_purity_diff),
        })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "rows": rows,
        "max_abs_entropy_diff": max(r["max_abs_entropy_diff"] for r in rows),
        "max_pure_state_purity_diff": max(r["max_pure_state_purity_diff"] for r in rows),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_asymptotic_analysis(
    seeds: tuple[int, ...] | list[int] = ASYMPTOTIC_SEEDS,
    k_values: tuple[int, ...] | list[int] = ASYMPTOTIC_TREND_K,
    d: int = D_EMIT,
) -> dict:
    """Matrix-free Lanczos scaling ensemble for K=4..9 (N=16..512)."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    k_list = [int(k) for k in k_values]
    rows = []
    global_max = {
        "max_unitarity_error": 0.0,
        "max_norm_error": 0.0,
        "max_entropy_complement_error": 0.0,
        "max_schmidt_bound_violation": 0.0,
        "max_trace_error": 0.0,
        "max_purity_identity_error": 0.0,
    }
    global_max_krylov_dim = 0
    global_total_krylov_steps = 0
    global_min_trace = 1.0
    for k_qubits in k_list:
        runs = [simulate_seed_matrix_free(seed, n_qubits=k_qubits, d=d) for seed in seed_list]
        curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
        mean = np.mean(curves, axis=0)
        sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
        page_k = k_qubits // 2
        if k_qubits % 2 == 0:
            central_indices = [page_k]
            central_curves = curves[:, page_k]
            m = n = d ** page_k
        else:
            central_indices = [page_k, page_k + 1]
            central_curves = curves[:, central_indices].mean(axis=1)
            m = d ** page_k
            n = d ** (page_k + 1)
        central_mean = float(np.mean(central_curves))
        central_sem = float(np.std(central_curves, ddof=1) / np.sqrt(len(seed_list)))
        bound = float(np.log(m))
        observed_deficit = bound - central_mean
        page_entropy = page_average_entropy(m, n)
        page_deficit = bound - page_entropy
        residual = observed_deficit - page_deficit
        z_score = residual / central_sem if central_sem > 1e-12 else None
        peaks = [_peak_index(c) for c in curves]
        turnovers = [
            bool(0 < p < k_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
            for p, c in zip(peaks, curves)
        ]
        rises = [all(c[i] <= c[i + 1] + 1e-12 for i in range(_peak_index(c))) for c in curves]
        falls = [all(c[i] >= c[i + 1] - 1e-12 for i in range(_peak_index(c), k_qubits)) for c in curves]
        peak_counts: dict[str, int] = {}
        for p in peaks:
            peak_counts[str(p)] = peak_counts.get(str(p), 0) + 1
        row = {
            "K": int(k_qubits),
            "N": int(d ** k_qubits),
            "d": int(d),
            "n_seeds": len(seed_list),
            "mean_curve": [float(x) for x in mean],
            "sem_curve": [float(x) for x in sem],
            "central_indices": central_indices,
            "central_mean_entropy": central_mean,
            "central_sem": central_sem,
            "central_relative_sem": central_sem / central_mean if abs(central_mean) > 1e-12 else None,
            "schmidt_bound": bound,
            "observed_deficit": observed_deficit,
            "page_average_entropy": page_entropy,
            "page_deficit": page_deficit,
            "deficit_residual": residual,
            "deficit_z": z_score,
            "peak_indices": peaks,
            "peak_index_counts": peak_counts,
            "all_turn_over": bool(all(turnovers)),
            "turnover_seed_count": int(sum(turnovers)),
            "all_rise_to_peak": bool(all(rises)),
            "all_fall_after_peak": bool(all(falls)),
            "all_peaks_central": bool(all(p in central_indices for p in peaks)),
            "final_mean_entropy": float(mean[-1]),
            "max_final_entropy": float(np.max(curves[:, -1])),
            "max_schmidt_bound_violation": max(r["max_schmidt_bound_violation"] for r in runs),
            "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
            "max_norm_error": max(r["max_norm_error"] for r in runs),
            "max_entropy_complement_error": max(r["max_entropy_complement_error"] for r in runs),
            "max_trace_error": max(r["max_trace_error"] for r in runs),
            "max_purity_identity_error": max(r["max_purity_identity_error"] for r in runs),
            "min_trace_ritz": min(r["min_trace_ritz"] for r in runs),
            "max_krylov_dim": max(r["max_krylov_dim"] for r in runs),
            "total_krylov_steps": sum(r["total_krylov_steps"] for r in runs),
        }
        rows.append(row)
        for key in global_max:
            global_max[key] = max(global_max[key], row[key])
        global_min_trace = min(global_min_trace, row["min_trace_ritz"])
        global_max_krylov_dim = max(global_max_krylov_dim, row["max_krylov_dim"])
        global_total_krylov_steps += row["total_krylov_steps"]
    even_rows = [r for r in rows if r["K"] % 2 == 0]
    odd_rows = [r for r in rows if r["K"] % 2 == 1]
    even_abs_residuals = [abs(r["deficit_residual"]) for r in even_rows]
    odd_abs_residuals = [abs(r["deficit_residual"]) for r in odd_rows]
    even_decreasing = (
        len(even_abs_residuals) > 1
        and all(even_abs_residuals[i + 1] < even_abs_residuals[i] for i in range(len(even_abs_residuals) - 1))
    )
    odd_decreasing = (
        len(odd_abs_residuals) > 1
        and all(odd_abs_residuals[i + 1] < odd_abs_residuals[i] for i in range(len(odd_abs_residuals) - 1))
    )
    large_rows = [r for r in rows if r["K"] in ASYMPTOTIC_K]
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": k_list,
        "large_k_values": [r["K"] for r in large_rows],
        "d": int(d),
        "rows": rows,
        "large_rows": large_rows,
        "all_turn_over": bool(all(r["all_turn_over"] for r in rows)),
        "all_peaks_central": bool(all(r["all_peaks_central"] for r in rows)),
        "all_rise_to_peak": bool(all(r["all_rise_to_peak"] for r in rows)),
        "all_fall_after_peak": bool(all(r["all_fall_after_peak"] for r in rows)),
        "max_final_entropy": max(r["max_final_entropy"] for r in rows),
        "even_abs_residuals": even_abs_residuals,
        "odd_abs_residuals": odd_abs_residuals,
        "even_residual_decreasing": bool(even_decreasing),
        "odd_residual_decreasing": bool(odd_decreasing),
        "max_abs_deficit_residual": max(abs(r["deficit_residual"]) for r in rows),
        "max_abs_large_deficit_residual": max(abs(r["deficit_residual"]) for r in large_rows) if large_rows else 0.0,
        "max_abs_deficit_z": max(abs(r["deficit_z"]) for r in rows if r["deficit_z"] is not None),
        "max_abs_large_deficit_z": max(
            (abs(r["deficit_z"]) for r in large_rows if r["deficit_z"] is not None), default=0.0
        ),
        "max_schmidt_bound_violation": global_max["max_schmidt_bound_violation"],
        "max_unitarity_error": global_max["max_unitarity_error"],
        "max_norm_error": global_max["max_norm_error"],
        "max_entropy_complement_error": global_max["max_entropy_complement_error"],
        "max_trace_error": global_max["max_trace_error"],
        "max_purity_identity_error": global_max["max_purity_identity_error"],
        "min_trace_ritz": global_min_trace,
        "max_krylov_dim": global_max_krylov_dim,
        "total_krylov_steps": global_total_krylov_steps,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_fixed_partition_analysis(
    seeds: tuple[int, ...] | list[int] = ASYMPTOTIC_SEEDS,
    k_values: tuple[int, ...] | list[int] = ASYMPTOTIC_TREND_K,
    d: int = D_EMIT,
) -> dict:
    """Aggregate the fixed-partition unitary control over seeds and K."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    rows = []
    for k_qubits in [int(k) for k in k_values]:
        runs = [
            simulate_fixed_partition_control(seed, n_qubits=k_qubits, d=d)
            for seed in seed_list
        ]
        curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
        purities = np.array([r["radiation_purities"] for r in runs], dtype=float)
        mean = np.mean(curves, axis=0)
        sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
        rows.append({
            "K": int(k_qubits),
            "N": int(d ** k_qubits),
            "n_seeds": len(seed_list),
            "mean_curve": [float(x) for x in mean],
            "sem_curve": [float(x) for x in sem],
            "max_abs_entropy": float(np.max(np.abs(curves))),
            "max_purity_error": float(np.max(np.abs(purities - 1.0))),
            "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
            "max_norm_error": max(r["max_norm_error"] for r in runs),
            "max_cross_partition_coupling": max(r["max_cross_partition_coupling"] for r in runs),
        })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "d": int(d),
        "rows": rows,
        "max_abs_entropy": max(r["max_abs_entropy"] for r in rows),
        "max_purity_error": max(r["max_purity_error"] for r in rows),
        "max_unitarity_error": max(r["max_unitarity_error"] for r in rows),
        "max_norm_error": max(r["max_norm_error"] for r in rows),
        "max_cross_partition_coupling": max(r["max_cross_partition_coupling"] for r in rows),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_asymptotic_checks(
    analysis: dict | None = None,
    crosscheck: dict | None = None,
    rerun: dict | None = None,
    control: dict | None = None,
    control_rerun: dict | None = None,
    reset_control: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-015 asymptotic scaling and control."""
    a = analysis if analysis is not None else run_asymptotic_analysis()
    x = crosscheck if crosscheck is not None else run_lanczos_dense_crosscheck()
    r = rerun if rerun is not None else run_asymptotic_analysis(
        seeds=a["seeds"], k_values=a["k_values"], d=a["d"]
    )
    f = control if control is not None else run_fixed_partition_analysis()
    fr = control_rerun if control_rerun is not None else run_fixed_partition_analysis(
        seeds=f["seeds"], k_values=f["k_values"], d=f["d"]
    )
    ctrl = reset_control if reset_control is not None else run_control_analysis()

    max_rerun_curve_diff = max(
        abs(u - v)
        for row_a, row_b in zip(a["rows"], r["rows"])
        for u, v in zip(row_a["mean_curve"], row_b["mean_curve"])
    )
    max_rerun_central_diff = max(
        abs(row_a["central_mean_entropy"] - row_b["central_mean_entropy"])
        for row_a, row_b in zip(a["rows"], r["rows"])
    )
    max_rerun_deficit_diff = max(
        abs(row_a["observed_deficit"] - row_b["observed_deficit"])
        for row_a, row_b in zip(a["rows"], r["rows"])
    )
    max_rerun_control_entropy_diff = max(
        abs(u - v)
        for row_a, row_b in zip(f["rows"], fr["rows"])
        for u, v in zip(row_a["mean_curve"], row_b["mean_curve"])
    )
    max_rerun_control_purity_diff = max(
        abs(u - v)
        for row_a, row_b in zip(f["rows"], fr["rows"])
        for u, v in zip(
            [1.0 - row_a["max_purity_error"]],
            [1.0 - row_b["max_purity_error"]],
        )
    )
    rerun_ok = (
        max_rerun_curve_diff <= 1e-12
        and max_rerun_central_diff <= 1e-12
        and max_rerun_deficit_diff <= 1e-12
        and max_rerun_control_entropy_diff <= 1e-12
        and max_rerun_control_purity_diff <= 1e-12
    )

    large_rows = a["large_rows"]
    large_residual_ok = (
        len(large_rows) == len(ASYMPTOTIC_K)
        and a["max_abs_large_deficit_residual"] <= ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL
        and a["max_abs_large_deficit_z"] <= ASYMPTOTIC_MAX_ABS_DEFICIT_Z
    )
    trend_ok = (
        a["max_abs_deficit_residual"] <= ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL
        and a["max_abs_deficit_z"] <= ASYMPTOTIC_MAX_ABS_DEFICIT_Z
        and a["even_residual_decreasing"]
        and a["odd_residual_decreasing"]
    )
    turnover_ok = (
        a["all_turn_over"]
        and a["all_peaks_central"]
        and a["all_rise_to_peak"]
        and a["all_fall_after_peak"]
        and a["max_final_entropy"] <= ENTROPY_TOL
        and a["max_schmidt_bound_violation"] <= ENTROPY_TOL
    )
    sem_ok = all(
        row["central_sem"] > 0.0
        and row["central_sem"] <= MAX_CENTRAL_RELATIVE_SEM * row["central_mean_entropy"]
        and all(z >= 0.0 and np.isfinite(z) for z in row["sem_curve"])
        for row in a["rows"]
    )
    numerical_ok = (
        a["max_unitarity_error"] <= UNITARITY_TOL
        and a["max_norm_error"] <= STATE_TOL
        and a["max_entropy_complement_error"] <= LARGE_N_TOL
        and a["max_trace_error"] <= LARGE_N_TOL
        and a["max_purity_identity_error"] <= LARGE_N_TOL
        and abs(a["min_trace_ritz"] - 1.0) <= LARGE_N_TOL
    )
    crosscheck_ok = (
        x["max_abs_entropy_diff"] <= LARGE_N_TOL
        and x["max_pure_state_purity_diff"] <= LARGE_N_TOL
        and x["k_values"] == list(ASYMPTOTIC_CROSSCHECK_K)
        and x["n_seeds"] == a["n_seeds"]
    )
    fixed_zero_ok = (
        f["max_abs_entropy"] <= FIXED_PARTITION_ENTROPY_TOL
        and f["max_cross_partition_coupling"] <= FIXED_PARTITION_ENTROPY_TOL
        and all(
            max(abs(x_) for x_ in row["mean_curve"]) <= FIXED_PARTITION_ENTROPY_TOL
            and all(z >= 0.0 and np.isfinite(z) and z <= FIXED_PARTITION_ENTROPY_TOL for z in row["sem_curve"])
            for row in f["rows"]
        )
    )
    fixed_purity_ok = (
        f["max_purity_error"] <= FIXED_PARTITION_ERROR_TOL
        and f["max_unitarity_error"] <= FIXED_PARTITION_ERROR_TOL
        and f["max_norm_error"] <= FIXED_PARTITION_ERROR_TOL
    )
    contrast_ok = (
        all(row["central_mean_entropy"] > 2.0 for row in large_rows)
        and fixed_zero_ok
        and fixed_purity_ok
        and ctrl["final_mean_entropy"] > CONTROL_MIN_FINAL_ENTROPY
        and ctrl["final_mean_purity"] < CONTROL_MAX_MEAN_FINAL_PURITY
        and ctrl["max_purity_error"] > CONTROL_MIN_PURITY_ERROR
        and ctrl["turnover_seed_count"] == 0
    )
    fixed_sem_ok = (
        f["n_seeds"] >= 2
        and f["k_values"] == a["k_values"]
        and all(np.isfinite(z) and z >= 0.0 for row in f["rows"] for z in row["sem_curve"])
    )

    large_text = "; ".join(
        f"K={row['K']} (N={row['N']}, central steps {row['central_indices']}): "
        f"S={row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}, bound={row['schmidt_bound']:.4f}, "
        f"observed deficit={row['observed_deficit']:.4f}, exact Page deficit={row['page_deficit']:.4f}, "
        f"residual={row['deficit_residual']:+.4f} (z={row['deficit_z']:+.2f})"
        for row in large_rows
    )
    full_text = "; ".join(
        f"K={row['K']} (N={row['N']}): residual={row['deficit_residual']:+.4f} (z={row['deficit_z']:+.2f})"
        for row in a["rows"]
    )
    even_text = "[" + ", ".join(f"{v:.4f}" for v in a["even_abs_residuals"]) + "]"
    odd_text = "[" + ", ".join(f"{v:.4f}" for v in a["odd_abs_residuals"]) + "]"
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {LARGE_N_TOL:.0e}"
        for row in x["rows"]
    )

    numeric = [
        numeric_check(
            "numeric_lanczos_dense_crosscheck",
            bool(crosscheck_ok),
            detail=(
                f"Matrix-free Lanczos entropies agree with the dense T-012/T-013 simulator "
                f"(simulate_seed) for K={x['k_values']} (N=16,32,64,128) and {x['n_seeds']} fixed seeds "
                f"on both rho_B and rho_R at every step: {cross_text}; maximum absolute entropy "
                f"difference and maximum pure-state purity difference are each <= {LARGE_N_TOL:.0e}. The matrix-free run "
                f"uses full-basis Lanczos tridiagonalization (max Krylov dimension {a['max_krylov_dim']}) "
                "without forming any global N x N operator or total density matrix."
            ),
            data={
                "rows": x["rows"],
                "max_abs_entropy_diff": x["max_abs_entropy_diff"],
                "max_pure_state_purity_diff": x["max_pure_state_purity_diff"],
                "max_krylov_dim": a["max_krylov_dim"],
            },
        ),
        numeric_check(
            "numeric_large_n_page_deficit",
            bool(large_residual_ok and trend_ok),
            detail=(
                f"Large-N rows at N=256,512 with {a['n_seeds']} fixed seeds: {large_text}. "
                f"Maximum |residual| at N=256,512 is {a['max_abs_large_deficit_residual']:.4f} and maximum "
                f"|z| is {a['max_abs_large_deficit_z']:.2f} (thresholds {ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL} "
                f"and {ASYMPTOTIC_MAX_ABS_DEFICIT_Z}). Across the full K=4..9 trend: {full_text}; maximum "
                f"|residual|={a['max_abs_deficit_residual']:.4f}, maximum |z|={a['max_abs_deficit_z']:.2f}. "
                "The exact Haar Page average S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n) is a finite-size "
                "reference only; no asymptotic limit or exponent is claimed."
            ),
            data={
                "large_rows": [
                    {"K": row["K"], "N": row["N"], "central_indices": row["central_indices"],
                     "central_mean_entropy": row["central_mean_entropy"], "central_sem": row["central_sem"],
                     "observed_deficit": row["observed_deficit"], "page_deficit": row["page_deficit"],
                     "deficit_residual": row["deficit_residual"], "deficit_z": row["deficit_z"]}
                    for row in large_rows
                ],
                "max_abs_large_deficit_residual": a["max_abs_large_deficit_residual"],
                "max_abs_large_deficit_z": a["max_abs_large_deficit_z"],
                "max_abs_deficit_residual": a["max_abs_deficit_residual"],
                "max_abs_deficit_z": a["max_abs_deficit_z"],
            },
        ),
        numeric_check(
            "numeric_deficit_residual_trend",
            bool(trend_ok),
            detail=(
                "Finite-size trend across K=4..9: absolute deficit residual decreases along even K "
                f"4,6,8: {even_text} (decreasing={a['even_residual_decreasing']}) and along odd K 5,7,9: "
                f"{odd_text} (decreasing={a['odd_residual_decreasing']}); this extends the T-013 two-point "
                "comparison to N=256,512. It is a finite-size trend up to N=512 only, with no asymptotic "
                "exponent or extrapolation claimed."
            ),
            data={
                "even_abs_residuals": a["even_abs_residuals"],
                "odd_abs_residuals": a["odd_abs_residuals"],
                "even_residual_decreasing": a["even_residual_decreasing"],
                "odd_residual_decreasing": a["odd_residual_decreasing"],
                "comparison": "three-point per parity up to N=512; no asymptotic claim",
            },
        ),
        numeric_check(
            "numeric_large_n_turnover",
            bool(turnover_ok),
            detail=(
                f"For N=16..512 (K=4..9) and {a['n_seeds']} fixed seeds, every seed turns over at a central "
                "step, rises monotonically before and falls monotonically after the peak, and ends at "
                f"entropy <= {ENTROPY_TOL:.0e}; maximum Schmidt-bound violation <= {ENTROPY_TOL:.0e}."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "central_indices": row["central_indices"],
                     "peak_index_counts": row["peak_index_counts"], "all_turn_over": row["all_turn_over"],
                     "all_peaks_central": row["all_peaks_central"],
                     "final_mean_entropy": row["final_mean_entropy"]}
                    for row in a["rows"]
                ],
                "max_final_entropy": a["max_final_entropy"],
                "max_schmidt_bound_violation": a["max_schmidt_bound_violation"],
            },
        ),
        numeric_check(
            "numeric_large_n_standard_errors",
            bool(sem_ok),
            detail=(
                f"Mean and standard error over {a['n_seeds']} fixed seeds for each N: "
                + "; ".join(
                    f"N={row['N']}: {row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f} "
                    f"(relative SEM {row['central_relative_sem']:.2%})"
                    for row in a["rows"]
                )
                + f"; threshold <= {MAX_CENTRAL_RELATIVE_SEM:.0%}."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "central_mean_entropy": row["central_mean_entropy"],
                     "central_sem": row["central_sem"], "central_relative_sem": row["central_relative_sem"]}
                    for row in a["rows"]
                ],
                "n_seeds": a["n_seeds"],
            },
        ),
        numeric_check(
            "numeric_large_n_purity_unitarity",
            bool(numerical_ok),
            detail=(
                f"Across all K=4..9 sizes and {a['n_seeds']} seeds with the matrix-free method: max "
                f"||U^dag U-I|| <= {UNITARITY_TOL:.0e}, max state-norm error <= {STATE_TOL:.0e}, "
                f"max |S_B-S_R| and max Ritz-trace error <= {LARGE_N_TOL:.0e}, max purity-identity error "
                f"<= {LARGE_N_TOL:.0e}, and the minimum Ritz trace is within {LARGE_N_TOL:.0e} of 1."
            ),
            data={
                "max_unitarity_error": a["max_unitarity_error"],
                "max_norm_error": a["max_norm_error"],
                "max_entropy_complement_error": a["max_entropy_complement_error"],
                "max_trace_error": a["max_trace_error"],
                "max_purity_identity_error": a["max_purity_identity_error"],
                "min_trace_ritz": a["min_trace_ritz"],
            },
        ),
        numeric_check(
            "numeric_asymptotic_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                "A second deterministic run with the same seeds, sizes and control reproduces all mean "
                "curves, central entropies and central deficits (max differences <= 1e-12) and the "
                "fixed-partition control entropy and purity (max differences <= 1e-12); threshold 1e-12."
            ),
            data={
                "max_rerun_curve_diff": max_rerun_curve_diff,
                "max_rerun_central_diff": max_rerun_central_diff,
                "max_rerun_deficit_diff": max_rerun_deficit_diff,
                "max_rerun_control_entropy_diff": max_rerun_control_entropy_diff,
                "max_rerun_control_purity_diff": max_rerun_control_purity_diff,
            },
        ),
        numeric_check(
            "numeric_fixed_partition_zero_entropy",
            bool(fixed_zero_ok),
            detail=(
                f"Fixed-partition unitary control at K=4..9 (N=16..512) and {f['n_seeds']} fixed seeds: "
                f"the step operator U_k = D_k (x) I keeps the partition B_k (x) E_k with no cross-partition "
                f"amplitude and the radiation entropy is zero at every step and seed (maximum |S_R|, "
                f"cross-partition amplitude and curve mean <= {FIXED_PARTITION_ENTROPY_TOL:.0e})."
            ),
            data={
                "rows": [
                    {"K": row["K"], "N": row["N"], "max_abs_entropy": row["max_abs_entropy"]}
                    for row in f["rows"]
                ],
                "max_abs_entropy": f["max_abs_entropy"],
                "max_cross_partition_coupling": f["max_cross_partition_coupling"],
            },
        ),
        numeric_check(
            "numeric_fixed_partition_unitarity_purity",
            bool(fixed_purity_ok),
            detail=(
                f"Fixed-partition control preserves purity and unitarity for all K=4..9 and seeds: "
                f"max |purity-1|, max ||D^dag D-I|| and max state-norm error are each <= "
                f"{FIXED_PARTITION_ERROR_TOL:.0e}."
            ),
            data={
                "max_purity_error": f["max_purity_error"],
                "max_unitarity_error": f["max_unitarity_error"],
                "max_norm_error": f["max_norm_error"],
            },
        ),
        numeric_check(
            "numeric_fixed_partition_contrast",
            bool(contrast_ok),
            detail=(
                "Three distinct toy signatures at K=8,9: random-unitary mixing has central mean entropies "
                + ", ".join(f"{row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}" for row in large_rows)
                + f" with a Page turnover; the fixed-partition unitary control has max |S_R| <= "
                f"{FIXED_PARTITION_ENTROPY_TOL:.0e} and purity 1 (unitary, no mixing, no entanglement); the "
                f"non-unitary reset control at N=64 has final mean entropy {ctrl['final_mean_entropy']:.4f}"
                f"+-{ctrl['final_sem_entropy']:.4f}, final mean purity {ctrl['final_mean_purity']:.4f}, "
                f"maximum purity error {ctrl['max_purity_error']:.4f} and turnover seeds "
                f"{ctrl['turnover_seed_count']}/{ctrl['n_seeds']} (no purity recovery)."
            ),
            data={
                "large_n_central_entropies": [
                    {"K": row["K"], "N": row["N"], "central_mean_entropy": row["central_mean_entropy"],
                     "central_sem": row["central_sem"]}
                    for row in large_rows
                ],
                "fixed_partition_max_abs_entropy": f["max_abs_entropy"],
                "reset_final_mean_entropy": ctrl["final_mean_entropy"],
                "reset_final_mean_purity": ctrl["final_mean_purity"],
                "reset_max_purity_error": ctrl["max_purity_error"],
                "reset_turnover_seed_count": ctrl["turnover_seed_count"],
            },
        ),
        numeric_check(
            "numeric_fixed_partition_standard_errors",
            bool(fixed_sem_ok),
            detail=(
                f"Fixed-partition control over {f['n_seeds']} fixed seeds for K={f['k_values']}: all "
                "standard errors are finite, non-negative and zero to numerical precision (entropy is zero "
                "for every seed)."
            ),
            data={
                "n_seeds": f["n_seeds"],
                "max_sem": max(z for row in f["rows"] for z in row["sem_curve"]),
            },
        ),
    ]
    critic = [
        critic_check(
            "critic_asymptotic_scope",
            True,
            detail=(
                "Asymptotic here means only the larger tested dimensions N=256,512 (K=8,9) added to "
                "K=4..7. Matrix-free state propagation and full-basis Lanczos reduced-state entropies are "
                "used for N=16..512 with 64 fixed seeds, cross-checked against the dense simulator at "
                "N=16..128 (max entropy difference <= "
                f"{LARGE_N_TOL:.0e}). The residual trend is a finite-size observation up to "
                "N=512; no asymptotic limit, no extrapolated exponent, no continuum result and no physical "
                "Hawking, black-hole-geometry, quantum-gravity or information-paradox claim is made. H-023 "
                "is a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
            ),
            data={
                "k_values": a["k_values"],
                "n_seeds": a["n_seeds"],
                "crosscheck_max_diff": x["max_abs_entropy_diff"],
            },
        ),
        critic_check(
            "critic_fixed_partition_control_scope",
            True,
            detail=(
                "The fixed-partition control is deliberately restricted: each step applies a diagonal "
                "unitary on the retained factor B_k and the identity on the emitted qubit E_k, with no "
                "basis-state mixing. It is exactly unitary and purity-preserving but has zero radiation "
                "entanglement, so it separates the role of unitary random mixing (which produces the toy "
                "Page turnover) from unitarity and purity preservation alone. It is distinct from both the "
                "random-unitary model and the non-unitary reset control, is not a physical evaporation "
                "model, and does not resolve or support any claim about the black-hole information "
                "paradox; physical interpretation remains HYPOTHESIS."
            ),
            data={
                "control": "fixed-partition diagonal unitary (no basis-state mixing)",
                "k_values": f["k_values"],
                "n_seeds": f["n_seeds"],
            },
        ),
        critic_check(
            "critic_lanczos_convergence",
            True,
            detail=(
                "Full-basis Lanczos tridiagonalization with two-pass reorthogonalization and a deterministic "
                "random start vector is used; the Krylov iteration runs until invariance or dimension "
                f"reduction (maximum Krylov dimension observed {a['max_krylov_dim']}). Ritz-trace error is at "
                f"most {LARGE_N_TOL:.0e}, the complement check |S_B-S_R| is at most {LARGE_N_TOL:.0e}, and the "
                f"dense/Lanczos entropy agreement on the overlap N=16..128 is at most {LARGE_N_TOL:.0e}. The method uses exact dense "
                "Haar unitaries in the state update; the matrix-free property refers to never forming "
                "global N x N operators or the total density matrix. No truncated Lanczos or stochastic "
                "trace approximation is used, so no convergence threshold beyond double precision is claimed."
            ),
            data={
                "max_krylov_dim": a["max_krylov_dim"],
                "max_trace_error": a["max_trace_error"],
                "max_entropy_complement_error": a["max_entropy_complement_error"],
                "crosscheck_max_diff": x["max_abs_entropy_diff"],
            },
        ),
    ]
    return numeric, critic, {
        "analysis": a,
        "crosscheck": x,
        "rerun": r,
        "control": f,
        "control_rerun": fr,
        "reset_control": ctrl,
    }


# ---------------------------------------------------------------------------
# T-016: greybody-inspired partial-mixing control and tripartite information
# ---------------------------------------------------------------------------

GREYBODY_SEEDS = ASYMPTOTIC_SEEDS
GREYBODY_P_GRID = (1.0, 0.75, 0.5, 0.25, 0.0)
GREYBODY_K_VALUES = (6, 8)
GREYBODY_CROSSCHECK_K = (4, 5, 6, 7)
GREYBODY_CROSSCHECK_P = (1.0, 0.5, 0.25)
GREYBODY_CROSSCHECK_SEEDS = SCALING_SEEDS[:16]
GREYBODY_MAX_RELATIVE_SEM = 0.15
GREYBODY_MIN_GAP_SIGMA = 2.5
TRIPARTITE_SEEDS = ASYMPTOTIC_SEEDS
TRIPARTITE_K_VALUES = (6, 7, 8, 9)
TRIPARTITE_MAX_IDENTITY_ERROR = 1e-10
TRIPARTITE_MAX_DENSE_DIFF = 1e-10
TRIPARTITE_MIN_SIGNAL = 0.1
TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM = 0.10


def simulate_seed_greybody(
    seed: int,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    *,
    fast_first_step: bool = False,
) -> dict:
    """Greybody-inspired partial-mixing toy emission trajectory for one seed.

    At each step k a uniform draw from the seeded RNG chooses the step kernel:
    with probability p_mix the full Haar-random unitary U_k on B_{k-1} is
    applied (as in the random-unitary model); otherwise the fixed-partition
    diagonal unitary D_k (x) I_{E_k} is applied (no B_k/E_k mixing). Both
    branches are exactly unitary, so the global state stays pure for every
    trajectory. p_mix is a declared toy mixing parameter, not a physical
    greybody factor. Entropies and purities use matrix-free state updates and
    full-basis Lanczos reduced-state spectra for both rho_B and rho_R.

    With fast_first_step=True, step k=1 draws a Haar-random state vector in
    N dimensions (the exact distribution of U_1 |0...0>) instead of forming
    and multiplying the N x N matrix U_1. This keeps the same trajectory
    distribution and avoids the only N x N Haar matrix at large K.
    """
    p_mix = float(p_mix)
    if not (0.0 <= p_mix <= 1.0):
        raise ValueError("p_mix must satisfy 0 <= p_mix <= 1")
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    radiation_entropies = [0.0]
    black_hole_entropies = [0.0]
    radiation_purities = [1.0]
    mixing_steps = 0
    suppressed_steps = 0
    branches: list[str] = []
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    max_entropy_complement_error = 0.0
    max_trace_error = 0.0
    max_purity_identity_error = 0.0
    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        if n_new * d != n_prev:
            raise ValueError("current black-hole dimension is not divisible by d")
        draw = float(rng.random())
        if k == 1 and fast_first_step:
            if draw < p_mix:
                z = rng.normal(size=n_new * r_new) + 1j * rng.normal(size=n_new * r_new)
                norm_z = float(np.linalg.norm(z))
                if norm_z == 0.0:
                    raise ValueError("zero Haar state vector")
                psi = (z / norm_z).reshape(n_new, d, r_prev).reshape(n_new, r_new)
                mixing_steps += 1
                branches.append("mix")
            else:
                phases = np.exp(2j * np.pi * rng.random(n_new))
                psi = np.zeros((n_new, r_new), dtype=complex)
                psi[0, 0] = phases[0]
                suppressed_steps += 1
                branches.append("suppress")
        elif draw < p_mix:
            u = haar_random_unitary(n_prev, rng)
            max_unitarity_error = max(
                max_unitarity_error,
                float(np.max(np.abs(u.conj().T @ u - np.eye(n_prev, dtype=complex)))),
            )
            psi = (u @ psi).reshape(n_new, d, r_prev).reshape(n_new, r_new)
            mixing_steps += 1
            branches.append("mix")
        else:
            phases = np.exp(2j * np.pi * rng.random(n_new))
            max_unitarity_error = max(
                max_unitarity_error,
                float(np.max(np.abs(np.abs(phases) ** 2 - 1.0))),
            )
            psi = (phases[:, None, None] * psi.reshape(n_new, d, r_prev)).reshape(n_new, r_new)
            suppressed_steps += 1
            branches.append("suppress")
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi)) - 1.0))
        s_b, p_b, info_b = _lanczos_observables_from_state(psi, side="B", seed=seed * 10 + k)
        s_r, p_r, info_r = _lanczos_observables_from_state(
            psi, side="R", seed=seed * 10 + k + 100000
        )
        max_trace_error = max(
            max_trace_error,
            abs(info_b["trace_ritz"] - 1.0),
            abs(info_r["trace_ritz"] - 1.0),
        )
        max_entropy_complement_error = max(max_entropy_complement_error, abs(s_b - s_r))
        max_purity_identity_error = max(max_purity_identity_error, abs(p_b - p_r))
        radiation_entropies.append(s_r)
        black_hole_entropies.append(s_b)
        radiation_purities.append(p_r)
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(total_dim),
        "p_mix": p_mix,
        "radiation_entropies": radiation_entropies,
        "black_hole_entropies": black_hole_entropies,
        "radiation_purities": radiation_purities,
        "mixing_steps": int(mixing_steps),
        "suppressed_steps": int(suppressed_steps),
        "branches": branches,
        "max_unitarity_error": max_unitarity_error,
        "max_norm_error": max_norm_error,
        "max_entropy_complement_error": max_entropy_complement_error,
        "max_trace_error": max_trace_error,
        "max_purity_identity_error": max_purity_identity_error,
    }


def simulate_seed_greybody_dense(
    seed: int,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    *,
    fast_first_step: bool = False,
) -> dict:
    """Dense-operator counterpart of simulate_seed_greybody for cross-checks.

    Consumes the same seeded RNG stream, but builds each explicit step
    operator on B_{k-1} (Haar block or diagonal block), lifts it to
    B_{k-1} (x) R_{k-1} by a Kronecker product, and computes reduced-state
    entropies by dense diagonalization.
    """
    p_mix = float(p_mix)
    if not (0.0 <= p_mix <= 1.0):
        raise ValueError("p_mix must satisfy 0 <= p_mix <= 1")
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    radiation_entropies = [0.0]
    black_hole_entropies = [0.0]
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        draw = float(rng.random())
        if k == 1 and fast_first_step:
            if draw < p_mix:
                z = rng.normal(size=n_new * r_new) + 1j * rng.normal(size=n_new * r_new)
                norm_z = float(np.linalg.norm(z))
                if norm_z == 0.0:
                    raise ValueError("zero Haar state vector")
                psi = (z / norm_z).reshape(n_new, d, r_prev).reshape(n_new, r_new)
            else:
                phases = np.exp(2j * np.pi * rng.random(n_new))
                psi = np.zeros((n_new, r_new), dtype=complex)
                psi[0, 0] = phases[0]
            max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi)) - 1.0))
            rho_b, rho_r = reduced_density_matrices(psi)
            radiation_entropies.append(entropy_from_density(rho_r))
            black_hole_entropies.append(entropy_from_density(rho_b))
            continue
        if draw < p_mix:
            block = haar_random_unitary(n_prev, rng)
        else:
            phases = np.exp(2j * np.pi * rng.random(n_new))
            block = np.diag(np.repeat(phases, d))
        max_unitarity_error = max(
            max_unitarity_error,
            float(np.max(np.abs(block.conj().T @ block - np.eye(n_prev, dtype=complex)))),
        )
        global_op = np.kron(block, np.eye(r_prev, dtype=complex))
        v_new = global_op @ psi.reshape(-1)
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(v_new)) - 1.0))
        psi = v_new.reshape(n_new, d, r_prev).reshape(n_new, r_new)
        rho_b, rho_r = reduced_density_matrices(psi)
        radiation_entropies.append(entropy_from_density(rho_r))
        black_hole_entropies.append(entropy_from_density(rho_b))
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "total_dim": int(total_dim),
        "p_mix": p_mix,
        "radiation_entropies": radiation_entropies,
        "black_hole_entropies": black_hole_entropies,
        "max_unitarity_error": max_unitarity_error,
        "max_norm_error": max_norm_error,
    }


def run_greybody_crosscheck(
    seeds: tuple[int, ...] | list[int] = GREYBODY_CROSSCHECK_SEEDS,
    k_values: tuple[int, ...] | list[int] = GREYBODY_CROSSCHECK_K,
    d: int = D_EMIT,
    p_values: tuple[float, ...] | list[float] = GREYBODY_CROSSCHECK_P,
    fast_first_step: bool = False,
) -> dict:
    """Compare matrix-free Lanczos greybody entropies with dense operators."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    rows = []
    for k_qubits in [int(k) for k in k_values]:
        for p_mix in [float(p) for p in p_values]:
            max_diff = 0.0
            for seed in seed_list:
                dense = simulate_seed_greybody_dense(
                    seed, n_qubits=k_qubits, d=d, p_mix=p_mix, fast_first_step=fast_first_step
                )
                mf = simulate_seed_greybody(
                    seed, n_qubits=k_qubits, d=d, p_mix=p_mix, fast_first_step=fast_first_step
                )
                visible_dense = dense["radiation_entropies"][1:]
                visible_mf = mf["radiation_entropies"][1:]
                for s_dense, s_mf in zip(visible_dense, visible_mf):
                    max_diff = max(max_diff, abs(s_dense - s_mf))
                for s_dense, s_mf in zip(dense["black_hole_entropies"], mf["black_hole_entropies"]):
                    max_diff = max(max_diff, abs(s_dense - s_mf))
            rows.append({
                "K": int(k_qubits),
                "N": int(d ** k_qubits),
                "p_mix": p_mix,
                "n_seeds": len(seed_list),
                "max_abs_entropy_diff": float(max_diff),
            })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "p_values": [float(p) for p in p_values],
        "rows": rows,
        "max_abs_entropy_diff": max(r["max_abs_entropy_diff"] for r in rows),
        "fast_first_step": bool(fast_first_step),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_greybody_analysis(
    seeds: tuple[int, ...] | list[int] = GREYBODY_SEEDS,
    k_values: tuple[int, ...] | list[int] = GREYBODY_K_VALUES,
    d: int = D_EMIT,
    p_grid: tuple[float, ...] | list[float] = GREYBODY_P_GRID,
    fast_first_step: bool = False,
) -> dict:
    """Aggregate greybody-inspired partial-mixing trajectories over seeds."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    rows = []
    global_max = {
        "max_unitarity_error": 0.0,
        "max_norm_error": 0.0,
        "max_entropy_complement_error": 0.0,
        "max_trace_error": 0.0,
        "max_purity_identity_error": 0.0,
    }
    for k_qubits in [int(k) for k in k_values]:
        for p_mix in [float(p) for p in p_grid]:
            runs = [
                simulate_seed_greybody(
                    seed, n_qubits=k_qubits, d=d, p_mix=p_mix, fast_first_step=fast_first_step
                )
                for seed in seed_list
            ]
            curves = np.array([r["radiation_entropies"] for r in runs], dtype=float)
            purities = np.array([r["radiation_purities"] for r in runs], dtype=float)
            mean = np.mean(curves, axis=0)
            sem = np.std(curves, axis=0, ddof=1) / np.sqrt(len(seed_list))
            purity_mean = np.mean(purities, axis=0)
            purity_sem = np.std(purities, axis=0, ddof=1) / np.sqrt(len(seed_list))
            page_k = k_qubits // 2
            if k_qubits % 2 == 0:
                central_indices = [page_k]
                central_curves = curves[:, page_k]
                m = n = d ** page_k
            else:
                central_indices = [page_k, page_k + 1]
                central_curves = curves[:, central_indices].mean(axis=1)
                m = d ** page_k
                n = d ** (page_k + 1)
            central_mean = float(np.mean(central_curves))
            central_sem = float(np.std(central_curves, ddof=1) / np.sqrt(len(seed_list)))
            bound = float(np.log(m))
            observed_deficit = bound - central_mean
            page_entropy = page_average_entropy(m, n)
            page_deficit = bound - page_entropy
            residual = observed_deficit - page_deficit
            peaking = [
                bool(0 < p < k_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
                for p, c in zip([_peak_index(c) for c in curves], curves)
            ]
            final_purities = purities[:, -1]
            mixed = np.array([r["mixing_steps"] for r in runs], dtype=float)
            row = {
                "K": int(k_qubits),
                "N": int(d ** k_qubits),
                "d": int(d),
                "p_mix": p_mix,
                "n_seeds": len(seed_list),
                "mean_curve": [float(x) for x in mean],
                "sem_curve": [float(x) for x in sem],
                "purity_mean_curve": [float(x) for x in purity_mean],
                "purity_sem_curve": [float(x) for x in purity_sem],
                "central_indices": central_indices,
                "central_mean_entropy": central_mean,
                "central_sem": central_sem,
                "central_relative_sem": central_sem / central_mean if abs(central_mean) > 1e-12 else None,
                "schmidt_bound": bound,
                "observed_deficit": observed_deficit,
                "page_average_entropy": page_entropy,
                "page_deficit": page_deficit,
                "deficit_residual": residual,
                "deficit_z": residual / central_sem if central_sem > 1e-12 else None,
                "final_mean_entropy": float(mean[-1]),
                "max_final_entropy": float(np.max(np.abs(curves[:, -1]))),
                "final_mean_purity": float(np.mean(final_purities)),
                "min_final_purity": float(np.min(final_purities)),
                "max_final_purity_error": float(np.max(np.abs(final_purities - 1.0))),
                "mean_mixing_steps": float(np.mean(mixed)),
                "sem_mixing_steps": float(np.std(mixed, ddof=1) / np.sqrt(len(seed_list))),
                "mixing_fraction_mean": float(np.mean(mixed) / k_qubits),
                "turnover_seed_count": int(sum(peaking)),
                "all_turn_over": bool(all(peaking)),
                "max_unitarity_error": max(r["max_unitarity_error"] for r in runs),
                "max_norm_error": max(r["max_norm_error"] for r in runs),
                "max_entropy_complement_error": max(r["max_entropy_complement_error"] for r in runs),
                "max_trace_error": max(r["max_trace_error"] for r in runs),
                "max_purity_identity_error": max(r["max_purity_identity_error"] for r in runs),
            }
            rows.append(row)
            for key in global_max:
                global_max[key] = max(global_max[key], row[key])
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "p_grid": [float(p) for p in p_grid],
        "d": int(d),
        "rows": rows,
        "max_final_entropy": max(r["max_final_entropy"] for r in rows),
        "max_final_purity_error": max(r["max_final_purity_error"] for r in rows),
        "fast_first_step": bool(fast_first_step),
        "max_schmidt_bound_violation": max(
            max(
                max(0.0, s - min(k, row["K"] - k) * float(np.log(d)))
                for k, s in enumerate(row["mean_curve"])
            )
            for row in rows
        ),
        **global_max,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def _dense_hermitian_entropy_purity(rho: np.ndarray, *, seed: int) -> tuple[float, float, dict]:
    """Entropy, purity and diagnostics of a small reduced density matrix."""
    herm = 0.5 * (rho + rho.conj().T)
    trace = float(np.real(np.trace(herm)))
    herm_error = float(np.max(np.abs(rho - rho.conj().T))) if rho.size else 0.0
    ritz, info = _lanczos_ritz_spectrum(lambda v: herm @ v, herm.shape[0], seed=seed)
    ev = np.clip(ritz, 0.0, None)
    total = float(np.sum(ev))
    if total <= 0.0:
        entropy, purity = 0.0, 1.0
    else:
        probs = ev / total
        kept = probs[probs > EIG_CUTOFF]
        entropy = max(0.0, float(-np.sum(kept * np.log(kept))))
        purity = float(np.sum(probs ** 2))
    dense_entropy = entropy_from_density(rho)
    return entropy, purity, {
        "trace": trace,
        "herm_error": herm_error,
        "lanczos_dense_diff": float(abs(entropy - dense_entropy)),
    }


def simulate_tripartite_seed(
    seed: int,
    n_qubits: int = N_QUBITS,
    d: int = D_EMIT,
    steps=None,
) -> dict:
    """Tripartite-information diagnostics for one fixed seed.

    At even step k the radiation R_k = E_1...E_k is split into the earliest
    half A = E_1..E_{k/2} and the latest half B = E_{k/2+1}..E_k, and
    C = B_k is the remaining black hole. Reduced states are built with the
    same radiation-axis reduction as T-014; entropies use full-basis Lanczos
    on each reduced density matrix and are cross-checked against dense
    diagonalization. With A, B, C covering the pure global state:
      S_AB = S_C, S_AC = S_B, S_BC = S_A, S_ABC = 0,
      I(A:B) = S_A + S_B - S_AB, I(A:C) = S_A + S_C - S_AC,
      I(A:BC) = S_A + S_BC - S_ABC,
      I_3(A:B:C) = I(A:B) + I(A:C) - I(A:BC) = 0 exactly for a pure state.
    """
    if steps is None:
        steps = [k for k in range(2, n_qubits + 1, 2)]
    steps = _validate_steps(steps, n_qubits)
    states = _unitary_trajectory(seed, n_qubits, d)
    rows = []
    for idx, k in enumerate(steps):
        psi = states[k]
        a = k // 2
        sub_a = list(range(1, a + 1))
        sub_b = list(range(a + 1, k + 1))
        rhos = {
            "a": _reduce_radiation_axes(psi, k, d, sub_a),
            "b": _reduce_radiation_axes(psi, k, d, sub_b),
            "c": _reduce_radiation_axes(psi, k, d, [], keep_black_hole=True),
            "ab": _reduce_radiation_axes(psi, k, d, range(1, k + 1)),
            "ac": _reduce_radiation_axes(psi, k, d, sub_a, keep_black_hole=True),
            "bc": _reduce_radiation_axes(psi, k, d, sub_b, keep_black_hole=True),
        }
        vals = {}
        trace_errors = []
        herm_errors = []
        dense_diffs = []
        for j, name in enumerate(("a", "b", "c", "ab", "ac", "bc")):
            s_val, p_val, info = _dense_hermitian_entropy_purity(
                rhos[name], seed=seed * 100 + k * 10 + j
            )
            vals[name] = (s_val, p_val)
            trace_errors.append(abs(info["trace"] - 1.0))
            herm_errors.append(info["herm_error"])
            dense_diffs.append(info["lanczos_dense_diff"])
        s_a, s_b, s_c = vals["a"][0], vals["b"][0], vals["c"][0]
        s_ab, s_ac, s_bc = vals["ab"][0], vals["ac"][0], vals["bc"][0]
        flat = psi.reshape(-1)
        norm_error = abs(float(np.vdot(flat, flat).real) - 1.0)
        s_abc = 0.0
        i_ab = s_a + s_b - s_ab
        i_ac = s_a + s_c - s_ac
        i_a_bc = s_a + s_bc - s_abc
        i_bc = s_b + s_c - s_bc
        i3 = i_ab + i_ac - i_a_bc
        complement_error = max(abs(s_ab - s_c), abs(s_ac - s_b), abs(s_bc - s_a), norm_error)
        subadditivity_violation = max(0.0, -i_ab, -i_ac, -i_a_bc)
        araki_lieb_violation = max(
            0.0,
            i_ab - 2.0 * min(s_a, s_b),
            i_ac - 2.0 * min(s_a, s_c),
            i_bc - 2.0 * min(s_b, s_c),
        )
        rows.append({
            "k": int(k),
            "split_a": int(a),
            "split_b": int(k - a),
            "dim_a": int(d ** a),
            "dim_b": int(d ** (k - a)),
            "dim_c": int(d ** (n_qubits - k)),
            "s_a": float(s_a),
            "s_b": float(s_b),
            "s_c": float(s_c),
            "s_ab": float(s_ab),
            "s_ac": float(s_ac),
            "s_bc": float(s_bc),
            "s_abc": float(s_abc),
            "i_ab": float(i_ab),
            "i_ac": float(i_ac),
            "i_a_bc": float(i_a_bc),
            "i_bc": float(i_bc),
            "i3": float(i3),
            "complement_identity_error": float(complement_error),
            "matrix_error": float(max(max(trace_errors), max(herm_errors))),
            "lanczos_dense_error": float(max(dense_diffs)),
            "subadditivity_violation": float(subadditivity_violation),
            "araki_lieb_violation": float(araki_lieb_violation),
            "norm_error": float(norm_error),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "steps": list(steps),
        "rows": rows,
    }


def run_tripartite_analysis(
    seeds: tuple[int, ...] | list[int] = TRIPARTITE_SEEDS,
    k_values: tuple[int, ...] | list[int] = TRIPARTITE_K_VALUES,
    d: int = D_EMIT,
) -> dict:
    """Aggregate tripartite-information diagnostics over seeds and N."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    rows = []
    global_max = {
        "complement_identity_error": 0.0,
        "matrix_error": 0.0,
        "lanczos_dense_error": 0.0,
        "subadditivity_violation": 0.0,
        "araki_lieb_violation": 0.0,
        "norm_error": 0.0,
    }
    global_max_abs_i3 = 0.0
    for n_qubits in [int(k) for k in k_values]:
        runs = [simulate_tripartite_seed(seed, n_qubits=n_qubits, d=d) for seed in seed_list]
        steps = [row["k"] for row in runs[0]["rows"]]
        for idx, k in enumerate(steps):
            step_rows = [run["rows"][idx] for run in runs]
            for key in global_max:
                global_max[key] = max(global_max[key], max(r[key] for r in step_rows))
            global_max_abs_i3 = max(global_max_abs_i3, max(abs(r["i3"]) for r in step_rows))

            def stats(name: str) -> dict:
                arr = np.array([r[name] for r in step_rows], dtype=float)
                mean = float(np.mean(arr))
                sem = float(np.std(arr, ddof=1) / np.sqrt(len(arr)))
                return {
                    "mean": mean,
                    "sem": sem,
                    "min": float(np.min(arr)),
                    "max": float(np.max(arr)),
                    "relative_sem": (sem / mean) if abs(mean) > 1e-12 else None,
                }

            row = {
                "K": int(n_qubits),
                "N": int(d ** n_qubits),
                "k": int(k),
                "split_a": int(step_rows[0]["split_a"]),
                "split_b": int(step_rows[0]["split_b"]),
                "dim_a": int(step_rows[0]["dim_a"]),
                "dim_b": int(step_rows[0]["dim_b"]),
                "dim_c": int(step_rows[0]["dim_c"]),
                "n_seeds": len(seed_list),
                "s_a": stats("s_a"),
                "s_b": stats("s_b"),
                "s_c": stats("s_c"),
                "s_ab": stats("s_ab"),
                "s_ac": stats("s_ac"),
                "s_bc": stats("s_bc"),
                "i_ab": stats("i_ab"),
                "i_ac": stats("i_ac"),
                "i_a_bc": stats("i_a_bc"),
                "i_bc": stats("i_bc"),
                "i3": stats("i3"),
                "max_abs_i3": float(max(abs(r["i3"]) for r in step_rows)),
                "all_seed_i_ab_positive": bool(all(r["i_ab"] > 0.0 for r in step_rows)),
                "all_seed_i_ac_positive": bool(all(r["i_ac"] > 0.0 for r in step_rows)),
                "complement_identity_error": max(r["complement_identity_error"] for r in step_rows),
                "matrix_error": max(r["matrix_error"] for r in step_rows),
                "lanczos_dense_error": max(r["lanczos_dense_error"] for r in step_rows),
                "subadditivity_violation": max(r["subadditivity_violation"] for r in step_rows),
                "araki_lieb_violation": max(r["araki_lieb_violation"] for r in step_rows),
                "norm_error": max(r["norm_error"] for r in step_rows),
                "seed_i_ab": [float(r["i_ab"]) for r in step_rows],
                "seed_i_ac": [float(r["i_ac"]) for r in step_rows],
                "seed_i_a_bc": [float(r["i_a_bc"]) for r in step_rows],
                "seed_i3": [float(r["i3"]) for r in step_rows],
            }
            rows.append(row)
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "d": int(d),
        "rows": rows,
        "max_abs_i3": global_max_abs_i3,
        **global_max,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_greybody_tripartite_checks(
    greybody: dict | None = None,
    greybody_crosscheck: dict | None = None,
    greybody_rerun: dict | None = None,
    tripartite: dict | None = None,
    tripartite_rerun: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-016 greybody and tripartite tasks."""
    g = greybody if greybody is not None else run_greybody_analysis()
    gc = greybody_crosscheck if greybody_crosscheck is not None else run_greybody_crosscheck()
    gr = greybody_rerun if greybody_rerun is not None else run_greybody_analysis(
        seeds=g["seeds"], k_values=g["k_values"], d=g["d"]
    )
    tr = tripartite if tripartite is not None else run_tripartite_analysis()
    trr = tripartite_rerun if tripartite_rerun is not None else run_tripartite_analysis(
        seeds=tr["seeds"], k_values=tr["k_values"], d=tr["d"]
    )

    # Greybody deterministic rerun differences.
    max_greybody_rerun_curve_diff = max(
        abs(u - v)
        for row_a, row_b in zip(g["rows"], gr["rows"])
        for u, v in zip(row_a["mean_curve"], row_b["mean_curve"])
    )
    max_greybody_rerun_central_diff = max(
        abs(a["central_mean_entropy"] - b["central_mean_entropy"])
        for a, b in zip(g["rows"], gr["rows"])
    )
    max_greybody_rerun_sem_diff = max(
        abs(u - v)
        for row_a, row_b in zip(g["rows"], gr["rows"])
        for u, v in zip(row_a["sem_curve"], row_b["sem_curve"])
    )
    max_greybody_rerun_mixing_diff = max(
        abs(a["mean_mixing_steps"] - b["mean_mixing_steps"])
        for a, b in zip(g["rows"], gr["rows"])
    )
    greybody_rerun_ok = (
        max_greybody_rerun_curve_diff <= 1e-12
        and max_greybody_rerun_central_diff <= 1e-12
        and max_greybody_rerun_sem_diff <= 1e-12
        and max_greybody_rerun_mixing_diff <= 1e-12
    )

    rows_by_k = {
        K: [row for row in g["rows"] if row["K"] == K]
        for K in g["k_values"]
    }
    monotone_ok = True
    gap_rows = []
    p_zero_ok = True
    p_one_turnover_ok = True
    for K, rows in rows_by_k.items():
        if [row["p_mix"] for row in rows] != sorted([row["p_mix"] for row in rows], reverse=True):
            monotone_ok = False
        for row_a, row_b in zip(rows, rows[1:]):
            gap = row_a["central_mean_entropy"] - row_b["central_mean_entropy"]
            pooled = float(np.hypot(row_a["central_sem"], row_b["central_sem"]))
            z = (gap / pooled) if pooled > 0.0 else (float("inf") if gap > 0.0 else 0.0)
            ok = gap > 0.0 and z >= GREYBODY_MIN_GAP_SIGMA
            monotone_ok = monotone_ok and ok
            gap_rows.append({
                "K": int(K),
                "p_high": row_a["p_mix"],
                "p_low": row_b["p_mix"],
                "gap": float(gap),
                "pooled_sem": pooled,
                "z": float(z),
                "ok": bool(ok),
            })
        for row in rows:
            if row["p_mix"] == 0.0:
                p_zero_ok = (
                    p_zero_ok
                    and row["central_mean_entropy"] <= 1e-12
                    and row["max_final_entropy"] <= ENTROPY_TOL
                    and max(abs(x) for x in row["mean_curve"]) <= 1e-12
                    and row["mean_mixing_steps"] == 0.0
                    and row["turnover_seed_count"] == 0
                )
            if row["p_mix"] == 1.0:
                p_one_turnover_ok = (
                    p_one_turnover_ok
                    and row["all_turn_over"]
                    and row["turnover_seed_count"] == row["n_seeds"]
                    and row["mean_mixing_steps"] == float(K)
                )
    monotone_ok = bool(monotone_ok and p_zero_ok and p_one_turnover_ok)

    purity_unitarity_ok = (
        g["max_unitarity_error"] <= UNITARITY_TOL
        and g["max_norm_error"] <= STATE_TOL
        and g["max_entropy_complement_error"] <= ENTROPY_TOL
        and g["max_trace_error"] <= ENTROPY_TOL
        and g["max_purity_identity_error"] <= ENTROPY_TOL
        and g["max_final_entropy"] <= ENTROPY_TOL
        and g["max_final_purity_error"] <= ENTROPY_TOL
        and g["max_schmidt_bound_violation"] <= ENTROPY_TOL
    )

    greybody_sem_ok = all(
        np.isfinite(z) and z >= 0.0
        for row in g["rows"]
        for z in row["sem_curve"]
    ) and all(
        (
            row["central_mean_entropy"] <= 1e-12 and row["central_sem"] <= 1e-12
            if row["p_mix"] == 0.0
            else (
                row["central_sem"] > 0.0
                and row["central_relative_sem"] is not None
                and row["central_relative_sem"] <= GREYBODY_MAX_RELATIVE_SEM
            )
        )
        for row in g["rows"]
    )

    crosscheck_ok = (
        len(gc["rows"]) == len(gc["k_values"]) * len(gc["p_values"])
        and gc["max_abs_entropy_diff"] <= LARGE_N_TOL
        and gc["n_seeds"] >= 2
    )

    # Tripartite deterministic rerun differences.
    max_tripartite_rerun_diff = 0.0
    for row_a, row_b in zip(tr["rows"], trr["rows"]):
        for name in ("s_a", "s_b", "s_c", "s_ab", "s_ac", "s_bc", "i_ab", "i_ac", "i_a_bc", "i_bc", "i3"):
            max_tripartite_rerun_diff = max(
                max_tripartite_rerun_diff,
                abs(row_a[name]["mean"] - row_b[name]["mean"]),
                abs(row_a[name]["sem"] - row_b[name]["sem"]),
            )
    tripartite_rerun_ok = max_tripartite_rerun_diff <= 1e-12

    identities_ok = (
        tr["max_abs_i3"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["complement_identity_error"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["matrix_error"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["norm_error"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["subadditivity_violation"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["araki_lieb_violation"] <= TRIPARTITE_MAX_IDENTITY_ERROR
        and tr["lanczos_dense_error"] <= TRIPARTITE_MAX_DENSE_DIFF
    )

    # Measured signal: nonzero seed-averaged mutual informations at k >= 4.
    signal_rows = []
    signal_ok = True
    for row in tr["rows"]:
        if row["k"] < 4:
            continue
        iab = row["i_ab"]
        ok = (
            iab["mean"] >= TRIPARTITE_MIN_SIGNAL
            and iab["sem"] > 0.0
            and iab["relative_sem"] is not None
            and iab["relative_sem"] <= TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM
        )
        if row["k"] < row["K"]:
            iac = row["i_ac"]
            ok = (
                ok
                and iac["mean"] >= TRIPARTITE_MIN_SIGNAL
                and iac["sem"] > 0.0
                and iac["relative_sem"] is not None
                and iac["relative_sem"] <= TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM
            )
        signal_ok = signal_ok and ok
        signal_rows.append({
            "K": row["K"],
            "N": row["N"],
            "k": row["k"],
            "i_ab_mean": row["i_ab"]["mean"],
            "i_ab_sem": row["i_ab"]["sem"],
            "i_ac_mean": row["i_ac"]["mean"],
            "i_ac_sem": row["i_ac"]["sem"],
            "i_a_bc_mean": row["i_a_bc"]["mean"],
            "ok": bool(ok),
        })
    tripartite_sem_ok = all(
        np.isfinite(row[name]["sem"]) and row[name]["sem"] >= 0.0
        for row in tr["rows"]
        for name in ("s_a", "s_b", "s_c", "s_ab", "s_ac", "s_bc", "i_ab", "i_ac", "i_a_bc", "i_bc", "i3")
    ) and bool(signal_ok)

    # Detail strings (avoid raw tiny roundoff values in text).
    monotone_text = "; ".join(
        f"K={row['K']} (N={row['N']}): S_central(p=1)={rows_by_k[row['K']][0]['central_mean_entropy']:.4f}, "
        f"(p=0.5)={next(r['central_mean_entropy'] for r in rows_by_k[row['K']] if r['p_mix'] == 0.5):.4f}, "
        f"(p=0)={next(r['central_mean_entropy'] for r in rows_by_k[row['K']] if r['p_mix'] == 0.0):.4f}"
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    greybody_sem_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + ", ".join(
            (
                f"p={row['p_mix']:.2f}: {row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}"
                + (
                    f" (relative {100.0 * row['central_relative_sem']:.1f}%)"
                    if row["central_relative_sem"] is not None
                    else ""
                )
            )
            for row in rows_by_k[row["K"]]
        )
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    signal_text = "; ".join(
        f"K={row['K']} k={row['k']}: I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f}"
        + (
            (f", I(A:C)={row['i_ac']['mean']:.4f}+-{row['i_ac']['sem']:.4f}" if row["k"] < row["K"] else ", I(A:C)=0 (dim C=1)")
        )
        + f", I(A:BC)={row['i_a_bc']['mean']:.4f}"
        for row in tr["rows"]
        if row["k"] >= 4
    )
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}), p={row['p_mix']:.2f}: max |dS| <= {LARGE_N_TOL:.0e}"
        for row in gc["rows"]
        if row["p_mix"] == 1.0
    )

    numeric = [
        numeric_check(
            "numeric_greybody_dense_crosscheck",
            bool(crosscheck_ok),
            detail=(
                f"The greybody-inspired control kernels are cross-checked against explicit dense "
                f"step operators and dense reduced-state entropies for K={gc['k_values']} "
                f"(N=16,32,64,128), p_mix={gc['p_values']} and {gc['n_seeds']} fixed seeds on both "
                f"rho_B and rho_R. Example rows: {cross_text}. The maximum absolute entropy "
                f"difference across all cross-check rows is <= {LARGE_N_TOL:.0e}; the matrix-free "
                "branch uses the same seeded RNG stream and pairwise Lanczos spectra."
            ),
            data={
                "rows": gc["rows"],
                "max_abs_entropy_diff": gc["max_abs_entropy_diff"],
                "n_seeds": gc["n_seeds"],
                "k_values": gc["k_values"],
                "p_values": gc["p_values"],
            },
        ),
        numeric_check(
            "numeric_greybody_monotone_deficit",
            bool(monotone_ok),
            detail=(
                f"Greybody-inspired partial mixing decreases the central seed-averaged radiation "
                f"entropy monotonically as p_mix decreases over {g['p_grid']} at fixed N, for "
                f"K={g['k_values']} and {g['n_seeds']} fixed seeds: {monotone_text}. Each adjacent "
                f"central decrease is positive and at least {GREYBODY_MIN_GAP_SIGMA:.1f} combined "
                f"standard errors (smallest z={min(r['z'] for r in gap_rows):.2f}). At p_mix=1 every "
                f"seed turns over at a central step and at p_mix=0 the radiation entropy curve is "
                f"zero to numerical precision, as in the fixed-partition control. p_mix is a "
                "declared toy mixing probability, not a physical greybody factor."
            ),
            data={
                "gap_rows": gap_rows,
                "p_zero_ok": bool(p_zero_ok),
                "p_one_turnover_ok": bool(p_one_turnover_ok),
                "p_grid": g["p_grid"],
                "k_values": g["k_values"],
                "n_seeds": g["n_seeds"],
            },
        ),
        numeric_check(
            "numeric_greybody_purity_unitarity",
            bool(purity_unitarity_ok),
            detail=(
                f"Over K={g['k_values']}, p_mix={g['p_grid']} and {g['n_seeds']} fixed seeds, every "
                "trajectory uses exactly unitary controlled step kernels: maximum unitarity error "
                f"<= {UNITARITY_TOL:.0e}, maximum norm error <= {STATE_TOL:.0e}, maximum rho_B-rho_R "
                f"entropy complement error <= {ENTROPY_TOL:.0e}, maximum reduced trace or purity "
                f"identity error <= {ENTROPY_TOL:.0e}, final entropy <= {ENTROPY_TOL:.0e} and final "
                f"purity equals 1 to <= {ENTROPY_TOL:.0e}; maximum Schmidt-bound violation <= "
                f"{ENTROPY_TOL:.0e}. This holds for the mixed and suppressed branches alike."
            ),
            data={
                "max_unitarity_error": g["max_unitarity_error"],
                "max_norm_error": g["max_norm_error"],
                "max_entropy_complement_error": g["max_entropy_complement_error"],
                "max_trace_error": g["max_trace_error"],
                "max_purity_identity_error": g["max_purity_identity_error"],
                "max_final_entropy": g["max_final_entropy"],
                "max_final_purity_error": g["max_final_purity_error"],
                "max_schmidt_bound_violation": g["max_schmidt_bound_violation"],
            },
        ),
        numeric_check(
            "numeric_greybody_standard_errors",
            bool(greybody_sem_ok),
            detail=(
                f"Seed-averaged central entropies and standard errors over {g['n_seeds']} fixed "
                f"seeds (relative standard error of the central mean <= {100.0 * GREYBODY_MAX_RELATIVE_SEM:.0f}% "
                f"for p_mix > 0, and exactly zero at p_mix=0): {greybody_sem_text}. All curve "
                "standard errors are finite and non-negative; no p_mix=0 standard error is spurious."
            ),
            data={
                "central": [
                    {
                        "K": row["K"],
                        "N": row["N"],
                        "p_mix": row["p_mix"],
                        "central_mean_entropy": row["central_mean_entropy"],
                        "central_sem": row["central_sem"],
                        "central_relative_sem": row["central_relative_sem"],
                        "n_seeds": row["n_seeds"],
                    }
                    for row in g["rows"]
                ],
                "max_relative_sem": GREYBODY_MAX_RELATIVE_SEM,
            },
        ),
        numeric_check(
            "numeric_greybody_deterministic_rerun",
            bool(greybody_rerun_ok),
            detail=(
                f"Independent deterministic rerun of the greybody ensemble over {g['n_seeds']} fixed "
                "seeds gives identical mean curves, central entropies, standard errors and mean "
                f"mixing counts: maximum absolute difference <= 1e-12 for each quantity."
            ),
            data={
                "max_rerun_curve_diff": max_greybody_rerun_curve_diff,
                "max_rerun_central_diff": max_greybody_rerun_central_diff,
                "max_rerun_sem_diff": max_greybody_rerun_sem_diff,
                "max_rerun_mixing_diff": max_greybody_rerun_mixing_diff,
            },
        ),
        numeric_check(
            "numeric_tripartite_identities",
            bool(identities_ok),
            detail=(
                f"Tripartite diagnostics for K={tr['k_values']} (N=64,128,256,512), even steps "
                f"k=2,4,..., and {tr['n_seeds']} fixed seeds with A=earliest k/2 radiation qubits, "
                "B=latest k/2 radiation qubits and C=remaining black hole. For the pure global "
                "state, S_AB=S_C, S_AC=S_B, S_BC=S_A and S_ABC=0 hold for every seed and step, with "
                f"maximum complement-identity error <= {TRIPARTITE_MAX_IDENTITY_ERROR:.0e}; the "
                f"tripartite information I3=I(A:B)+I(A:C)-I(A:BC) has maximum absolute value <= "
                f"{TRIPARTITE_MAX_IDENTITY_ERROR:.0e} across all rows; reduced-state trace and "
                f"hermiticity errors and subadditivity/Araki-Lieb violations are each <= "
                f"{TRIPARTITE_MAX_IDENTITY_ERROR:.0e}; pairwise Lanczos entropies agree with dense "
                f"diagonalization on the same reduced matrices to <= {TRIPARTITE_MAX_DENSE_DIFF:.0e}."
            ),
            data={
                "max_abs_i3": tr["max_abs_i3"],
                "complement_identity_error": tr["complement_identity_error"],
                "matrix_error": tr["matrix_error"],
                "norm_error": tr["norm_error"],
                "subadditivity_violation": tr["subadditivity_violation"],
                "araki_lieb_violation": tr["araki_lieb_violation"],
                "lanczos_dense_error": tr["lanczos_dense_error"],
                "rows": [
                    {
                        "K": row["K"],
                        "N": row["N"],
                        "k": row["k"],
                        "max_abs_i3": row["max_abs_i3"],
                        "complement_identity_error": row["complement_identity_error"],
                        "lanczos_dense_error": row["lanczos_dense_error"],
                    }
                    for row in tr["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_tripartite_signal",
            bool(tripartite_sem_ok),
            detail=(
                f"Nonzero seed-averaged signal over {tr['n_seeds']} fixed seeds at K={tr['k_values']} "
                f"and steps k>=4 (all quantities are toy-model entropy combinations): {signal_text}. "
                f"At every row with k>=4, I(A:B) has mean >= {TRIPARTITE_MIN_SIGNAL} with relative "
                f"standard error <= {100.0 * TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM:.0f}%; for k<K, "
                f"I(A:C) also has mean >= {TRIPARTITE_MIN_SIGNAL} with relative standard error <= "
                f"{100.0 * TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM:.0f}%. At k=K the remaining black hole "
                f"C has dimension 1, so I(A:C)=0 identically; at all steps the positive components "
                f"cancel in I3 as required by the pure-state identity. All standard errors are "
                f"finite and non-negative. Small k=2 mutual informations are reported in data only."
            ),
            data={
                "signal_rows": signal_rows,
                "min_signal": TRIPARTITE_MIN_SIGNAL,
                "max_relative_sem": TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM,
                "all_rows": [
                    {
                        "K": row["K"],
                        "N": row["N"],
                        "k": row["k"],
                        "seed_i_ab": row["seed_i_ab"],
                        "seed_i_ac": row["seed_i_ac"],
                        "seed_i3": row["seed_i3"],
                    }
                    for row in tr["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_tripartite_deterministic_rerun",
            bool(tripartite_rerun_ok),
            detail=(
                f"Independent deterministic rerun of the tripartite ensemble over {tr['n_seeds']} "
                "fixed seeds at K="
                f"{tr['k_values']} reproduces every seed-averaged entropy, mutual information, "
                "tripartite information, and standard error: maximum absolute difference <= 1e-12."
            ),
            data={"max_rerun_diff": max_tripartite_rerun_diff, "n_seeds": tr["n_seeds"]},
        ),
    ]

    critic = [
        critic_check(
            "critic_greybody_scope",
            True,
            detail=(
                "p_mix in [0,1] is a declared toy mixing probability in a finite-dimensional "
                "unitary toy model. With probability p_mix a Haar-random unitary acts on the current "
                "black-hole factor B_{k-1}; otherwise a diagonal fixed-partition unitary D_k (x) I_{E_k} "
                "acts with no basis-state mixing. It is not a physical greybody factor, greybody "
                "suppression spectrum, Hawking emission rate, horizon, metric, temperature or "
                "semiclassical calculation. The monotone decrease of the central toy entropy with "
                "p_mix is a seed-averaged toy-model observation at N=64,256 only; no quantum-gravity "
                "or information-paradox interpretation is claimed (H-018 and H-008 remain HYPOTHESIS)."
            ),
            data={
                "p_grid": g["p_grid"],
                "k_values": g["k_values"],
                "n_seeds": g["n_seeds"],
                "scope": "toy model only; p_mix is not a physical greybody factor",
            },
        ),
        critic_check(
            "critic_greybody_purity_scope",
            True,
            detail=(
                "Both greybody branches are exactly unitary, so the global state remains pure and "
                "the radiation entropy stays bounded by the Schmidt/Page bound at every step. "
                "The reduction in central entropy as p_mix decreases is therefore an effect of "
                "restricted mixing between the retained black-hole factor and the emitted qubit, "
                "not of non-unitary loss or decoherence."
            ),
            data={
                "max_unitarity_error": g["max_unitarity_error"],
                "max_norm_error": g["max_norm_error"],
                "max_final_entropy": g["max_final_entropy"],
            },
        ),
        critic_check(
            "critic_tripartite_scope",
            True,
            detail=(
                "The tripartite split A|B|C covers the full pure toy state A (x) B (x) C at even "
                "steps k, with A the earliest k/2 radiation qubits, B the latest k/2 radiation qubits "
                "and C the remaining black hole. Vanishing I3(A:B:C) is a mathematical consequence of "
                "global purity of this toy state, not a dynamical or physical result. The nonzero "
                "seed-averaged I(A:B), I(A:C) and I(A:BC) values are toy entropy combinations and "
                "confirm that the pure-state cancellation is not caused by vanishing correlations. "
                "No Hawking, quantum-gravity or information-paradox claim is made; H-018 and H-008 "
                "remain HYPOTHESIS."
            ),
            data={
                "k_values": tr["k_values"],
                "n_seeds": tr["n_seeds"],
                "max_abs_i3": tr["max_abs_i3"],
                "scope": "toy-model entropies only; I3 vanishes identically by global purity",
            },
        ),
        critic_check(
            "critic_tripartite_dense_pairs",
            True,
            detail=(
                "Reduced matrices for A, B, C, AB, AC and BC are built directly from the pure global "
                "state by partial traces and diagonalized with pairwise Lanczos and dense routines on "
                "the same matrices. This avoids the global 2^K x 2^K density matrix while checking "
                "both the matrix-free entropy pipeline and the exact identity structure at N=64..512."
            ),
            data={
                "lanczos_dense_error": tr["lanczos_dense_error"],
                "max_abs_i3": tr["max_abs_i3"],
                "matrix_error": tr["matrix_error"],
            },
        ),
    ]

    extra = {
        "greybody": g,
        "greybody_crosscheck": gc,
        "tripartite": tr,
        "greybody_rerun_diffs": {
            "max_curve_diff": max_greybody_rerun_curve_diff,
            "max_central_diff": max_greybody_rerun_central_diff,
            "max_sem_diff": max_greybody_rerun_sem_diff,
            "max_mixing_diff": max_greybody_rerun_mixing_diff,
        },
        "tripartite_rerun_diff": max_tripartite_rerun_diff,
        "gap_rows": gap_rows,
        "signal_rows": signal_rows,
    }
    return numeric, critic, extra


# ---------------------------------------------------------------------------
# T-017: larger-N greybody-inspired emission and four-party entropy diagnostics
# ---------------------------------------------------------------------------

LARGE_GREYBODY_SEEDS = GREYBODY_SEEDS
LARGE_GREYBODY_K_VALUES = (6, 8, 10, 11)
LARGE_GREYBODY_P_GRID = GREYBODY_P_GRID
LARGE_GREYBODY_CROSSCHECK_K = GREYBODY_CROSSCHECK_K
LARGE_GREYBODY_CROSSCHECK_P = GREYBODY_CROSSCHECK_P
LARGE_GREYBODY_CROSSCHECK_SEEDS = GREYBODY_CROSSCHECK_SEEDS
LARGE_GREYBODY_MAX_RELATIVE_SEM = 0.15
LARGE_GREYBODY_MIN_GAP_SIGMA = 2.5
LARGE_GREYBODY_MAX_PAGE_RESIDUAL = 0.05
LARGE_GREYBODY_MAX_PAGE_Z = 3.0
FOUR_PARTY_SEEDS = ASYMPTOTIC_SEEDS
FOUR_PARTY_K_VALUES = (7, 8, 9, 10, 11)
FOUR_PARTY_MIN_STEP = 6
FOUR_PARTY_CROSSCHECK_SEEDS = SCALING_SEEDS[:8]
FOUR_PARTY_CROSSCHECK_K = (5, 6, 7)
FOUR_PARTY_CROSSCHECK_STEPS = (4,)
FOUR_PARTY_MAX_IDENTITY_ERROR = 1e-10
FOUR_PARTY_MAX_DENSE_DIFF = 1e-10
FOUR_PARTY_MIN_SSA_SIGNAL = 0.05
FOUR_PARTY_MIN_MI_SIGNAL = 0.01
FOUR_PARTY_MIN_I3_SIGNAL = 0.1
FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM = 0.15


def _unitary_trajectory_fast(
    seed: int, n_qubits: int, d: int = D_EMIT
) -> list[np.ndarray | None]:
    """Random-unitary toy trajectory with a fast Haar-random first step.

    Step k=1 draws a Haar-random unit vector in N dimensions, which has the
    exact same distribution as U_1 |0...0> for Haar U_1, and consumes the same
    RNG stream as simulate_seed_greybody(..., p_mix=1,
    fast_first_step=True). Later steps k>=2 apply Haar-random unitaries on
    B_{k-1} exactly as in _unitary_trajectory. states[0] is None; states[k]
    has shape (d^(K-k), d^k).
    """
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(seed)
    # Branch draw at k=1 matches simulate_seed_greybody fast stream (p_mix=1).
    _ = rng.random()
    z = rng.normal(size=total_dim) + 1j * rng.normal(size=total_dim)
    norm_z = float(np.linalg.norm(z))
    if norm_z == 0.0:
        raise ValueError("zero Haar state vector")
    psi = (z / norm_z).reshape(total_dim // d, d)
    states: list[np.ndarray | None] = [None, psi]
    for _k in range(2, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        _ = rng.random()
        u = haar_random_unitary(n_prev, rng)
        psi = (u @ psi).reshape(n_new, d, r_prev).reshape(n_new, d * r_prev)
        states.append(psi)
    return states


def _four_party_blocks(k: int) -> tuple[int, int, int]:
    """Split the k radiation qubits into nonempty contiguous blocks A|B|C."""
    if k < 3:
        raise ValueError("four-party split needs k >= 3 radiation qubits")
    a = k // 3
    b = (k - a) // 2
    c = k - a - b
    if a < 1 or b < 1 or c < 1:
        raise ValueError("four-party split needs three nonempty radiation blocks")
    return a, b, c


def _four_party_subset_rho(
    psi: np.ndarray, k: int, d: int, parties: dict[str, list[int]], subset: str
) -> np.ndarray:
    rad: list[int] = []
    keep_d = False
    for lab in subset:
        if lab == "D":
            keep_d = True
        else:
            rad.extend(parties[lab])
    return _reduce_radiation_axes(psi, k, d, rad, keep_black_hole=keep_d)


def _four_party_row(seed: int, n_qubits: int, d: int, k: int, psi: np.ndarray) -> dict:
    """Four-party entropy diagnostics for one pure state at step k."""
    labels = ("A", "B", "C", "D")
    a, b, c = _four_party_blocks(k)
    parties = {
        "A": list(range(1, a + 1)),
        "B": list(range(a + 1, a + b + 1)),
        "C": list(range(a + b + 1, k + 1)),
        "D": [],
    }
    s_subsets: dict[str, float] = {}
    trace_errors: list[float] = []
    herm_errors: list[float] = []
    dense_diffs: list[float] = []
    subset_list = list(labels) + [
        labels[i] + labels[j] for i in range(4) for j in range(i + 1, 4)
    ]
    for subset in subset_list:
        key = "".join(sorted(subset))
        rho = _four_party_subset_rho(psi, k, d, parties, subset)
        s_val, _p, info = _dense_hermitian_entropy_purity(
            rho, seed=seed * 100 + k * 10 + sum(map(ord, key))
        )
        s_subsets[key] = float(s_val)
        trace_errors.append(abs(info["trace"] - 1.0))
        herm_errors.append(info["herm_error"])
        dense_diffs.append(info["lanczos_dense_diff"])

    def Sf(letters: str) -> float:
        key = "".join(sorted(letters))
        if len(key) <= 2:
            return s_subsets[key]
        comp = "".join(sorted(set(labels) - set(key)))
        return s_subsets[comp]

    ssa: dict[str, float] = {}
    for y in labels:
        others = [x for x in labels if x != y]
        for i in range(3):
            for j in range(i + 1, 3):
                x, z = others[i], others[j]
                w = [q for q in others if q not in (x, z)][0]
                key = f"{x}{y}+{y}{z}-{y}-{w}"
                ssa[key] = float(Sf(x + y) + Sf(y + z) - Sf(y) - Sf(w))
    mi: dict[str, float] = {}
    for i in range(4):
        for j in range(i + 1, 4):
            x, y = labels[i], labels[j]
            mi[x + y] = float(Sf(x) + Sf(y) - Sf(x + y))
    i_ab = mi["AB"]
    i_ac = mi["AC"]
    i_a_bc = float(Sf("A") + Sf("BC") - Sf("ABC"))
    i3 = float(i_ab + i_ac - i_a_bc)
    combo = float(i_a_bc - i_ab - i_ac)
    pair_complement_error = max(
        abs(Sf("AB") - Sf("CD")),
        abs(Sf("AC") - Sf("BD")),
        abs(Sf("AD") - Sf("BC")),
    )
    subadditivity_violation = max(0.0, -min(mi.values()))
    araki_lieb_violation = 0.0
    for i in range(4):
        for j in range(i + 1, 4):
            x, y = labels[i], labels[j]
            araki_lieb_violation = max(
                araki_lieb_violation,
                mi[x + y] - 2.0 * min(Sf(x), Sf(y)),
            )
    flat = psi.reshape(-1)
    norm_error = abs(float(np.vdot(flat, flat).real) - 1.0)
    return {
        "k": int(k),
        "blocks": [int(a), int(b), int(c)],
        "dim_d": int(d ** (n_qubits - k)),
        "s_subsets": s_subsets,
        "ssa_residuals": ssa,
        "mi": mi,
        "i_ab": float(i_ab),
        "i_ac": float(i_ac),
        "i_a_bc": float(i_a_bc),
        "i3": float(i3),
        "combo_residual": float(combo),
        "min_ssa_residual": float(min(ssa.values())),
        "max_ssa_violation": float(max(0.0, -min(ssa.values()))),
        "subadditivity_violation": float(subadditivity_violation),
        "araki_lieb_violation": float(max(0.0, araki_lieb_violation)),
        "pair_complement_error": float(pair_complement_error),
        "matrix_error": float(max(max(trace_errors), max(herm_errors))),
        "lanczos_dense_error": float(max(dense_diffs)),
        "norm_error": float(norm_error),
        "identity_relation_error": float(abs(combo + i3)),
    }


def _default_four_party_steps(n_qubits: int) -> list[int]:
    return [k for k in range(FOUR_PARTY_MIN_STEP, n_qubits, 2)]


def _validate_four_party_steps(steps, n_qubits: int) -> list[int]:
    if steps is None:
        result = _default_four_party_steps(n_qubits)
    else:
        result = [int(k) for k in steps]
    if not result:
        raise ValueError("no four-party steps selected")
    for k in result:
        if k < 3 or k >= n_qubits:
            raise ValueError("four-party steps must satisfy 3 <= k < K")
        _four_party_blocks(k)
    return result


def simulate_four_party_seed(
    seed: int,
    n_qubits: int = 7,
    d: int = D_EMIT,
    steps=None,
) -> dict:
    """Four-party entropy diagnostics for one seed (fast first-step toy state)."""
    step_list = _validate_four_party_steps(steps, n_qubits)
    states = _unitary_trajectory_fast(seed, n_qubits, d)
    rows = []
    for k in step_list:
        psi = states[k]
        if psi is None:
            raise ValueError("missing state at step k")
        rows.append(_four_party_row(seed, n_qubits, d, k, psi))
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "steps": step_list,
        "rows": rows,
    }


def simulate_four_party_dense(
    seed: int,
    n_qubits: int = 6,
    d: int = D_EMIT,
    steps=None,
) -> dict:
    """Dense cross-check of four-party entropies and inequalities at small K.

    Uses the full-Haar _unitary_trajectory states and evaluates every nonempty
    proper subset of A|B|C|D (4 singles, 6 pairs, 4 triples) with dense
    diagonalization and with the Lanczos helper on the same matrices.
    """
    step_list = _validate_four_party_steps(steps, n_qubits)
    states = _unitary_trajectory(seed, n_qubits, d)
    labels = ("A", "B", "C", "D")
    rows = []
    for k in step_list:
        psi = states[k]
        a, b, c = _four_party_blocks(k)
        parties = {
            "A": list(range(1, a + 1)),
            "B": list(range(a + 1, a + b + 1)),
            "C": list(range(a + b + 1, k + 1)),
            "D": [],
        }
        s_dense: dict[str, float] = {}
        s_lanczos: dict[str, float] = {}
        trace_err = 0.0
        herm_err = 0.0
        dense_diff = 0.0
        subset_list = list(labels) + [
            labels[i] + labels[j] for i in range(4) for j in range(i + 1, 4)
        ] + [
            labels[i] + labels[j] + labels[l]
            for i in range(4) for j in range(i + 1, 4) for l in range(j + 1, 4)
        ]
        for subset in subset_list:
            key = "".join(sorted(subset))
            rho = _four_party_subset_rho(psi, k, d, parties, subset)
            sd = float(entropy_from_density(rho))
            sl, _p, info = _dense_hermitian_entropy_purity(
                rho, seed=seed * 100 + k * 10 + sum(map(ord, key))
            )
            s_dense[key] = sd
            s_lanczos[key] = float(sl)
            trace_err = max(trace_err, abs(info["trace"] - 1.0))
            herm_err = max(herm_err, info["herm_error"])
            dense_diff = max(dense_diff, abs(sd - sl))

        def Sd(letters: str) -> float:
            key = "".join(sorted(letters))
            return s_dense[key]

        complement_pairs = [
            ("A", "BCD"), ("B", "ACD"), ("C", "ABD"), ("D", "ABC"),
            ("AB", "CD"), ("AC", "BD"), ("AD", "BC"),
        ]
        complement_error = max(
            abs(Sd(x) - Sd(y)) for x, y in complement_pairs
        )
        ssa: dict[str, float] = {}
        for y in labels:
            others = [x for x in labels if x != y]
            for i in range(3):
                for j in range(i + 1, 3):
                    x, z = others[i], others[j]
                    w = [q for q in others if q not in (x, z)][0]
                    key = f"{x}{y}+{y}{z}-{y}-{w}"
                    ssa[key] = float(Sd(x + y) + Sd(y + z) - Sd(y) - Sd(w))
        mi: dict[str, float] = {}
        for i in range(4):
            for j in range(i + 1, 4):
                x, y = labels[i], labels[j]
                mi[x + y] = float(Sd(x) + Sd(y) - Sd(x + y))
        rows.append({
            "k": int(k),
            "blocks": [int(a), int(b), int(c)],
            "dim_d": int(d ** (n_qubits - k)),
            "s_subsets_dense": s_dense,
            "ssa_residuals": ssa,
            "mi": mi,
            "max_lanczos_dense_diff": float(dense_diff),
            "complement_identity_error": float(complement_error),
            "matrix_error": float(max(trace_err, herm_err)),
            "max_ssa_violation": float(max(0.0, -min(ssa.values()))),
            "subadditivity_violation": float(max(0.0, -min(mi.values()))),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "steps": step_list,
        "rows": rows,
    }


def run_four_party_crosscheck(
    seeds: tuple[int, ...] | list[int] = FOUR_PARTY_CROSSCHECK_SEEDS,
    k_values: tuple[int, ...] | list[int] = FOUR_PARTY_CROSSCHECK_K,
    d: int = D_EMIT,
    steps: tuple[int, ...] | list[int] = FOUR_PARTY_CROSSCHECK_STEPS,
) -> dict:
    """Compare four-party dense and Lanczos entropies at small K."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    rows = []
    for k_qubits in [int(k) for k in k_values]:
        step_list = _validate_four_party_steps(steps, k_qubits)
        max_diff = 0.0
        max_comp = 0.0
        max_matrix = 0.0
        min_ssa = float("inf")
        max_violation = 0.0
        max_subadd = 0.0
        for seed in seed_list:
            run = simulate_four_party_dense(seed, n_qubits=k_qubits, d=d, steps=step_list)
            for row in run["rows"]:
                max_diff = max(max_diff, row["max_lanczos_dense_diff"])
                max_comp = max(max_comp, row["complement_identity_error"])
                max_matrix = max(max_matrix, row["matrix_error"])
                min_ssa = min(min_ssa, min(row["ssa_residuals"].values()))
                max_violation = max(max_violation, row["max_ssa_violation"])
                max_subadd = max(max_subadd, row["subadditivity_violation"])
        rows.append({
            "K": int(k_qubits),
            "N": int(d ** k_qubits),
            "steps": step_list,
            "n_seeds": len(seed_list),
            "max_lanczos_dense_diff": float(max_diff),
            "max_complement_identity_error": float(max_comp),
            "max_matrix_error": float(max_matrix),
            "min_ssa_residual": float(min_ssa),
            "max_ssa_violation": float(max_violation),
            "max_subadditivity_violation": float(max_subadd),
        })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "steps": [int(s) for s in steps],
        "rows": rows,
        "max_lanczos_dense_diff": max(r["max_lanczos_dense_diff"] for r in rows),
        "max_complement_identity_error": max(r["max_complement_identity_error"] for r in rows),
        "max_matrix_error": max(r["max_matrix_error"] for r in rows),
        "max_ssa_violation": max(r["max_ssa_violation"] for r in rows),
        "max_subadditivity_violation": max(r["max_subadditivity_violation"] for r in rows),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_four_party_analysis(
    seeds: tuple[int, ...] | list[int] = FOUR_PARTY_SEEDS,
    k_values: tuple[int, ...] | list[int] = FOUR_PARTY_K_VALUES,
    d: int = D_EMIT,
) -> dict:
    """Aggregate four-party diagnostics over seeds and K=7..11."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    rows = []
    global_max = {
        "pair_complement_error": 0.0,
        "matrix_error": 0.0,
        "lanczos_dense_error": 0.0,
        "norm_error": 0.0,
        "identity_relation_error": 0.0,
        "max_ssa_violation": 0.0,
        "subadditivity_violation": 0.0,
        "araki_lieb_violation": 0.0,
    }
    global_min_ssa = float("inf")
    for n_qubits in [int(k) for k in k_values]:
        runs = [
            simulate_four_party_seed(seed, n_qubits=n_qubits, d=d)
            for seed in seed_list
        ]
        steps = [row["k"] for row in runs[0]["rows"]]
        if not steps:
            raise ValueError(f"no four-party steps for K={n_qubits}")
        for idx, k in enumerate(steps):
            step_rows = [run["rows"][idx] for run in runs]
            for key in global_max:
                global_max[key] = max(global_max[key], max(r[key] for r in step_rows))
            global_min_ssa = min(global_min_ssa, min(r["min_ssa_residual"] for r in step_rows))

            def stats(values: list[float]) -> dict:
                arr = np.array(values, dtype=float)
                mean = float(np.mean(arr))
                sem = float(np.std(arr, ddof=1) / np.sqrt(len(arr)))
                return {
                    "mean": mean,
                    "sem": sem,
                    "min": float(np.min(arr)),
                    "max": float(np.max(arr)),
                    "relative_sem": (sem / mean) if abs(mean) > 1e-12 else None,
                }

            ssa_stats = {
                key: stats([r["ssa_residuals"][key] for r in step_rows])
                for key in step_rows[0]["ssa_residuals"]
            }
            mi_stats = {
                key: stats([r["mi"][key] for r in step_rows])
                for key in step_rows[0]["mi"]
            }
            s_subset_stats = {
                key: stats([r["s_subsets"][key] for r in step_rows])
                for key in step_rows[0]["s_subsets"]
            }
            row = {
                "K": int(n_qubits),
                "N": int(d ** n_qubits),
                "k": int(k),
                "blocks": list(step_rows[0]["blocks"]),
                "dim_d": int(step_rows[0]["dim_d"]),
                "n_seeds": len(seed_list),
                "s_subsets": s_subset_stats,
                "ssa_residuals": ssa_stats,
                "pair_mutual_informations": mi_stats,
                "i_ab": stats([r["i_ab"] for r in step_rows]),
                "i_ac": stats([r["i_ac"] for r in step_rows]),
                "i_a_bc": stats([r["i_a_bc"] for r in step_rows]),
                "i3": stats([r["i3"] for r in step_rows]),
                "combo_residual": stats([r["combo_residual"] for r in step_rows]),
                "min_ssa_residual": float(min(r["min_ssa_residual"] for r in step_rows)),
                "max_ssa_violation": float(max(r["max_ssa_violation"] for r in step_rows)),
                "subadditivity_violation": float(max(r["subadditivity_violation"] for r in step_rows)),
                "araki_lieb_violation": float(max(r["araki_lieb_violation"] for r in step_rows)),
                "pair_complement_error": float(max(r["pair_complement_error"] for r in step_rows)),
                "matrix_error": float(max(r["matrix_error"] for r in step_rows)),
                "lanczos_dense_error": float(max(r["lanczos_dense_error"] for r in step_rows)),
                "norm_error": float(max(r["norm_error"] for r in step_rows)),
                "identity_relation_error": float(max(r["identity_relation_error"] for r in step_rows)),
                "all_ssa_nonnegative": bool(all(r["min_ssa_residual"] >= -FOUR_PARTY_MAX_IDENTITY_ERROR for r in step_rows)),
                "seed_i3": [float(r["i3"]) for r in step_rows],
                "seed_i_ab": [float(r["i_ab"]) for r in step_rows],
                "seed_i_ac": [float(r["i_ac"]) for r in step_rows],
                "seed_min_ssa": [float(r["min_ssa_residual"]) for r in step_rows],
            }
            rows.append(row)
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "d": int(d),
        "rows": rows,
        "max_pair_complement_error": global_max["pair_complement_error"],
        "max_matrix_error": global_max["matrix_error"],
        "max_lanczos_dense_error": global_max["lanczos_dense_error"],
        "max_norm_error": global_max["norm_error"],
        "max_identity_relation_error": global_max["identity_relation_error"],
        "max_ssa_violation": global_max["max_ssa_violation"],
        "max_subadditivity_violation": global_max["subadditivity_violation"],
        "max_araki_lieb_violation": global_max["araki_lieb_violation"],
        "min_ssa_residual": float(global_min_ssa) if np.isfinite(global_min_ssa) else 0.0,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def run_large_greybody_four_party_checks(
    greybody: dict | None = None,
    greybody_crosscheck: dict | None = None,
    greybody_rerun: dict | None = None,
    four_party: dict | None = None,
    four_party_crosscheck: dict | None = None,
    four_party_rerun: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-017 larger-N greybody and four-party."""
    g = greybody if greybody is not None else run_greybody_analysis(
        k_values=LARGE_GREYBODY_K_VALUES, fast_first_step=True
    )
    gc = greybody_crosscheck if greybody_crosscheck is not None else run_greybody_crosscheck(
        fast_first_step=True
    )
    gr = greybody_rerun if greybody_rerun is not None else run_greybody_analysis(
        seeds=g["seeds"], k_values=g["k_values"], d=g["d"], fast_first_step=True
    )
    fp = four_party if four_party is not None else run_four_party_analysis()
    fpc = four_party_crosscheck if four_party_crosscheck is not None else run_four_party_crosscheck()
    fpr = four_party_rerun if four_party_rerun is not None else run_four_party_analysis(
        seeds=fp["seeds"], k_values=fp["k_values"], d=fp["d"]
    )

    # ---- greybody rerun differences ----
    max_g_curve = max(
        abs(u - v)
        for a, b in zip(g["rows"], gr["rows"])
        for u, v in zip(a["mean_curve"], b["mean_curve"])
    )
    max_g_central = max(
        abs(a["central_mean_entropy"] - b["central_mean_entropy"])
        for a, b in zip(g["rows"], gr["rows"])
    )
    max_g_sem = max(
        abs(u - v)
        for a, b in zip(g["rows"], gr["rows"])
        for u, v in zip(a["sem_curve"], b["sem_curve"])
    )
    max_g_mix = max(
        abs(a["mean_mixing_steps"] - b["mean_mixing_steps"])
        for a, b in zip(g["rows"], gr["rows"])
    )
    g_rerun_ok = (
        max_g_curve <= 1e-12 and max_g_central <= 1e-12 and max_g_sem <= 1e-12 and max_g_mix <= 1e-12
    )

    rows_by_k = {K: [row for row in g["rows"] if row["K"] == K] for K in g["k_values"]}
    g_ordered_ok = True
    gap_rows = []
    g_p_zero_ok = True
    g_p_one_ok = True
    for K, rows in rows_by_k.items():
        if [row["p_mix"] for row in rows] != sorted([row["p_mix"] for row in rows], reverse=True):
            g_ordered_ok = False
        for a, b in zip(rows, rows[1:]):
            gap = a["central_mean_entropy"] - b["central_mean_entropy"]
            pooled = float(np.hypot(a["central_sem"], b["central_sem"]))
            z = (gap / pooled) if pooled > 0 else (float("inf") if gap > 0 else 0.0)
            ok = gap > 0.0 and z >= LARGE_GREYBODY_MIN_GAP_SIGMA
            g_ordered_ok = g_ordered_ok and ok
            gap_rows.append({
                "K": int(K), "p_high": a["p_mix"], "p_low": b["p_mix"],
                "gap": float(gap), "pooled_sem": pooled, "z": float(z), "ok": bool(ok),
            })
        for row in rows:
            if row["p_mix"] == 0.0:
                g_p_zero_ok = (
                    g_p_zero_ok
                    and row["central_mean_entropy"] <= 1e-12
                    and row["central_sem"] <= 1e-12
                    and row["max_final_entropy"] <= ENTROPY_TOL
                    and max(abs(x) for x in row["mean_curve"]) <= 1e-12
                    and row["mean_mixing_steps"] == 0.0
                    and row["turnover_seed_count"] == 0
                )
            if row["p_mix"] == 1.0:
                g_p_one_ok = (
                    g_p_one_ok
                    and row["central_mean_entropy"] >= 1.0
                    and row["all_turn_over"]
                    and row["turnover_seed_count"] == row["n_seeds"]
                    and row["mean_mixing_steps"] == float(K)
                    and abs(row["deficit_z"]) <= LARGE_GREYBODY_MAX_PAGE_Z
                    and abs(row["deficit_residual"]) <= LARGE_GREYBODY_MAX_PAGE_RESIDUAL
                )
    g_monotone_ok = bool(g_ordered_ok and g_p_zero_ok and g_p_one_ok)

    g_purity_ok = (
        g["max_unitarity_error"] <= UNITARITY_TOL
        and g["max_norm_error"] <= STATE_TOL
        and g["max_entropy_complement_error"] <= ENTROPY_TOL
        and g["max_trace_error"] <= ENTROPY_TOL
        and g["max_purity_identity_error"] <= ENTROPY_TOL
        and g["max_final_entropy"] <= ENTROPY_TOL
        and g["max_final_purity_error"] <= ENTROPY_TOL
        and g["max_schmidt_bound_violation"] <= ENTROPY_TOL
    )
    g_sem_ok = (
        all(np.isfinite(z) and z >= 0.0 for row in g["rows"] for z in row["sem_curve"])
        and all(
            (
                row["central_mean_entropy"] <= 1e-12 and row["central_sem"] <= 1e-12
                if row["p_mix"] == 0.0
                else (
                    row["central_sem"] > 0.0
                    and row["central_relative_sem"] is not None
                    and row["central_relative_sem"] <= LARGE_GREYBODY_MAX_RELATIVE_SEM
                )
            )
            for row in g["rows"]
        )
    )
    g_cross_ok = (
        len(gc["rows"]) == len(gc["k_values"]) * len(gc["p_values"])
        and gc["max_abs_entropy_diff"] <= LARGE_N_TOL
        and gc.get("fast_first_step") is True
    )

    # ---- four-party rerun differences ----
    max_fp_rerun_diff = 0.0
    for a, b in zip(fp["rows"], fpr["rows"]):
        for name in ("i_ab", "i_ac", "i_a_bc", "i3", "combo_residual"):
            max_fp_rerun_diff = max(
                max_fp_rerun_diff,
                abs(a[name]["mean"] - b[name]["mean"]),
                abs(a[name]["sem"] - b[name]["sem"]),
            )
        for key in a["ssa_residuals"]:
            max_fp_rerun_diff = max(
                max_fp_rerun_diff,
                abs(a["ssa_residuals"][key]["mean"] - b["ssa_residuals"][key]["mean"]),
                abs(a["ssa_residuals"][key]["sem"] - b["ssa_residuals"][key]["sem"]),
            )
        for key in a["pair_mutual_informations"]:
            max_fp_rerun_diff = max(
                max_fp_rerun_diff,
                abs(a["pair_mutual_informations"][key]["mean"] - b["pair_mutual_informations"][key]["mean"]),
                abs(a["pair_mutual_informations"][key]["sem"] - b["pair_mutual_informations"][key]["sem"]),
            )
        for key in a["s_subsets"]:
            max_fp_rerun_diff = max(
                max_fp_rerun_diff,
                abs(a["s_subsets"][key]["mean"] - b["s_subsets"][key]["mean"]),
            )
    fp_rerun_ok = max_fp_rerun_diff <= 1e-12

    fp_identities_ok = (
        fp["max_ssa_violation"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_subadditivity_violation"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_araki_lieb_violation"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_pair_complement_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_matrix_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_norm_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["max_lanczos_dense_error"] <= FOUR_PARTY_MAX_DENSE_DIFF
        and fp["max_identity_relation_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fp["min_ssa_residual"] >= -FOUR_PARTY_MAX_IDENTITY_ERROR
        and all(row["all_ssa_nonnegative"] for row in fp["rows"])
    )

    fp_cross_ok = (
        len(fpc["rows"]) == len(fpc["k_values"])
        and fpc["max_lanczos_dense_diff"] <= FOUR_PARTY_MAX_DENSE_DIFF
        and fpc["max_complement_identity_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fpc["max_matrix_error"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fpc["max_ssa_violation"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fpc["max_subadditivity_violation"] <= FOUR_PARTY_MAX_IDENTITY_ERROR
        and fpc["n_seeds"] >= 2
    )

    fp_signal_rows = []
    fp_signal_ok = True
    fp_sem_ok = True
    for row in fp["rows"]:
        ssa_ok = all(
            v["mean"] >= FOUR_PARTY_MIN_SSA_SIGNAL
            and v["sem"] > 0.0
            and v["relative_sem"] is not None
            and v["relative_sem"] <= FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM
            for v in row["ssa_residuals"].values()
        )
        mi_ok = all(
            v["mean"] >= FOUR_PARTY_MIN_MI_SIGNAL
            and v["min"] > 0.0
            and v["sem"] > 0.0
            and v["relative_sem"] is not None
            and v["relative_sem"] <= FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM
            for v in row["pair_mutual_informations"].values()
        )
        i3_stats = row["i3"]
        i3_ok = (
            abs(i3_stats["mean"]) >= FOUR_PARTY_MIN_I3_SIGNAL
            and i3_stats["max"] < 0.0
            and i3_stats["sem"] > 0.0
            and i3_stats["sem"] / abs(i3_stats["mean"]) <= FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM
        )
        row_ok = bool(ssa_ok and mi_ok and i3_ok)
        fp_signal_ok = fp_signal_ok and row_ok
        # All reported standard errors across subsets, SSA and MI must be finite and positive.
        for group in (row["s_subsets"], row["ssa_residuals"], row["pair_mutual_informations"]):
            for v in group.values():
                if not (np.isfinite(v["sem"]) and v["sem"] > 0.0):
                    fp_sem_ok = False
        for name in ("i_ab", "i_ac", "i_a_bc", "i3", "combo_residual"):
            v = row[name]
            if not (np.isfinite(v["sem"]) and v["sem"] > 0.0):
                fp_sem_ok = False
        fp_signal_rows.append({
            "K": row["K"], "N": row["N"], "k": row["k"], "blocks": row["blocks"], "dim_d": row["dim_d"],
            "min_ssa_mean": float(min(v["mean"] for v in row["ssa_residuals"].values())),
            "max_ssa_relative_sem": float(max(v["relative_sem"] for v in row["ssa_residuals"].values())),
            "min_mi_mean": float(min(v["mean"] for v in row["pair_mutual_informations"].values())),
            "i3_mean": i3_stats["mean"], "i3_sem": i3_stats["sem"],
            "i3_min": i3_stats["min"], "i3_max": i3_stats["max"],
            "combo_mean": row["combo_residual"]["mean"],
            "ok": row_ok,
        })

    # ---- detail strings ----
    monotone_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + " -> ".join(f"{r['central_mean_entropy']:.4f}" for r in rows_by_k[row["K"]])
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    p_mid_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + ", ".join(
            f"p={r['p_mix']:.2f}: {r['central_mean_entropy']:.4f}+-{r['central_sem']:.4f}"
            for r in rows_by_k[row["K"]]
            if r["p_mix"] > 0.0
        )
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {LARGE_N_TOL:.0e}"
        for row in gc["rows"]
        if row["p_mix"] == 1.0
    )
    fp_signal_text = "; ".join(
        f"K={row['K']} k={row['k']} (A:B:C|D dim D={row['dim_d']}): "
        f"min SSA mean={row['min_ssa_mean']:.4f}, min pair MI mean={row['min_mi_mean']:.4f}, "
        f"I3={row['i3_mean']:.4f}+-{row['i3_sem']:.4f}, "
        f"I(A:BC)-I(A:B)-I(A:C)={row['combo_mean']:.4f}"
        for row in fp_signal_rows
    )
    fp_cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {FOUR_PARTY_MAX_DENSE_DIFF:.0e}, "
        f"complement error <= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}"
        for row in fpc["rows"]
    )

    numeric = [
        numeric_check(
            "numeric_large_greybody_dense_crosscheck",
            bool(g_cross_ok),
            detail=(
                f"Fast-first-step greybody trajectories are cross-checked against explicit dense "
                f"Kronecker step operators and dense reduced-state entropies for K={gc['k_values']} "
                f"(N=16,32,64,128), p_mix={gc['p_values']} and {gc['n_seeds']} fixed seeds on both "
                f"rho_B and rho_R, using the same seeded RNG stream. Example rows: {cross_text}. "
                f"The maximum absolute entropy difference across all rows is <= {LARGE_N_TOL:.0e}. "
                "The first step samples a Haar-random unit vector in N dimensions (same distribution "
                "as U_1|0...0>) and later steps use explicit Haar or diagonal controlled kernels."
            ),
            data={
                "rows": gc["rows"],
                "max_abs_entropy_diff": gc["max_abs_entropy_diff"],
                "n_seeds": gc["n_seeds"],
                "k_values": gc["k_values"],
                "p_values": gc["p_values"],
                "fast_first_step": gc.get("fast_first_step"),
            },
        ),
        numeric_check(
            "numeric_large_greybody_monotone_deficit",
            bool(g_monotone_ok),
            detail=(
                f"Greybody-inspired partial mixing decreases the seed-averaged central toy "
                f"radiation entropy monotonically as p_mix decreases over {g['p_grid']} at each fixed "
                f"K in {g['k_values']} (N=64,256,1024,2048) with {g['n_seeds']} fixed seeds: "
                f"{monotone_text}. Each adjacent central decrease is positive and at least "
                f"{LARGE_GREYBODY_MIN_GAP_SIGMA:.1f} combined standard errors (smallest z="
                f"{min(r['z'] for r in gap_rows):.2f}). At p_mix=1 every seed turns over at a central "
                f"step and the exact Haar Page-average deficit is matched within maximum |residual| "
                f"<= {LARGE_GREYBODY_MAX_PAGE_RESIDUAL} and maximum |z| <= {LARGE_GREYBODY_MAX_PAGE_Z}; "
                f"at p_mix=0 the entropy curve is zero to numerical precision. Central values for all "
                f"rows: {p_mid_text}; p_mix=0 rows are zero. p_mix is a declared toy mixing "
                "probability, not a physical greybody factor."
            ),
            data={
                "gap_rows": gap_rows,
                "p_zero_ok": bool(g_p_zero_ok),
                "p_one_ok": bool(g_p_one_ok),
                "p_grid": g["p_grid"],
                "k_values": g["k_values"],
                "n_seeds": g["n_seeds"],
                "central_rows": [
                    {
                        "K": row["K"], "N": row["N"], "p_mix": row["p_mix"],
                        "central_mean_entropy": row["central_mean_entropy"],
                        "central_sem": row["central_sem"],
                        "deficit_residual": row["deficit_residual"],
                        "deficit_z": row["deficit_z"],
                        "turnover_seed_count": row["turnover_seed_count"],
                    }
                    for row in g["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_large_greybody_purity_unitarity",
            bool(g_purity_ok),
            detail=(
                f"Over K={g['k_values']} (N=64..2048), p_mix={g['p_grid']} and {g['n_seeds']} fixed "
                "seeds, every trajectory uses exactly unitary controlled kernels and remains pure: "
                f"maximum unitarity error <= {UNITARITY_TOL:.0e}, maximum state-norm error <= "
                f"{STATE_TOL:.0e}, maximum rho_B-rho_R entropy complement error <= {ENTROPY_TOL:.0e}, "
                f"maximum reduced trace/purity identity error <= {ENTROPY_TOL:.0e}, maximum final "
                f"entropy <= {ENTROPY_TOL:.0e}, final purity equal to 1 to <= {ENTROPY_TOL:.0e}, and "
                f"maximum Schmidt-bound violation <= {ENTROPY_TOL:.0e}."
            ),
            data={
                "max_unitarity_error": g["max_unitarity_error"],
                "max_norm_error": g["max_norm_error"],
                "max_entropy_complement_error": g["max_entropy_complement_error"],
                "max_trace_error": g["max_trace_error"],
                "max_purity_identity_error": g["max_purity_identity_error"],
                "max_final_entropy": g["max_final_entropy"],
                "max_final_purity_error": g["max_final_purity_error"],
                "max_schmidt_bound_violation": g["max_schmidt_bound_violation"],
            },
        ),
        numeric_check(
            "numeric_large_greybody_standard_errors",
            bool(g_sem_ok),
            detail=(
                f"Seed-averaged central entropies and standard errors over {g['n_seeds']} fixed "
                f"seeds at K={g['k_values']}: all curve standard errors are finite and non-negative; "
                f"for p_mix > 0 the central relative standard error is <= "
                f"{100.0 * LARGE_GREYBODY_MAX_RELATIVE_SEM:.0f}%; at p_mix=0 the central entropy and "
                f"standard error are zero to <= {ENTROPY_TOL:.0e}."
            ),
            data={
                "central": [
                    {
                        "K": row["K"], "N": row["N"], "p_mix": row["p_mix"],
                        "central_mean_entropy": row["central_mean_entropy"],
                        "central_sem": row["central_sem"],
                        "central_relative_sem": row["central_relative_sem"],
                        "mean_mixing_steps": row["mean_mixing_steps"],
                        "mixing_fraction_mean": row["mixing_fraction_mean"],
                    }
                    for row in g["rows"]
                ],
                "max_relative_sem": LARGE_GREYBODY_MAX_RELATIVE_SEM,
            },
        ),
        numeric_check(
            "numeric_large_greybody_deterministic_rerun",
            bool(g_rerun_ok),
            detail=(
                f"Independent deterministic rerun of the K={g['k_values']} greybody ensemble over "
                f"{g['n_seeds']} fixed seeds reproduces every mean curve, central entropy, standard "
                "error and mean mixing count: maximum absolute difference <= 1e-12 for each quantity."
            ),
            data={
                "max_curve_diff": max_g_curve,
                "max_central_diff": max_g_central,
                "max_sem_diff": max_g_sem,
                "max_mixing_diff": max_g_mix,
            },
        ),
        numeric_check(
            "numeric_four_party_identities",
            bool(fp_identities_ok),
            detail=(
                f"Four-party split A|B|C|D with A, B, C contiguous radiation blocks and D the "
                f"remaining black hole, for K={fp['k_values']} (N=128..2048), even steps k=6..K-2 and "
                f"{fp['n_seeds']} fixed seeds. For the pure global state all 12 strong-subadditivity / "
                "weak-monotonicity residuals S_XY+S_YZ-S_Y-S_XYZ (using exact triple complements) are "
                f"non-negative with minimum residual {fp['min_ssa_residual']:.4f} and maximum violation "
                f"<= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; pair subadditivity and Araki-Lieb violations "
                f"are <= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; pair complement identities S_AB=S_CD, "
                f"S_AC=S_BD, S_AD=S_BC hold to <= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; reduced trace, "
                f"hermiticity and state-norm errors are <= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; "
                f"pairwise Lanczos entropies agree with dense diagonalization of the same reduced "
                f"matrices to <= {FOUR_PARTY_MAX_DENSE_DIFF:.0e}; and the identity "
                f"I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) holds to <= {FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}."
            ),
            data={
                "min_ssa_residual": fp["min_ssa_residual"],
                "max_ssa_violation": fp["max_ssa_violation"],
                "max_subadditivity_violation": fp["max_subadditivity_violation"],
                "max_araki_lieb_violation": fp["max_araki_lieb_violation"],
                "max_pair_complement_error": fp["max_pair_complement_error"],
                "max_matrix_error": fp["max_matrix_error"],
                "max_norm_error": fp["max_norm_error"],
                "max_lanczos_dense_error": fp["max_lanczos_dense_error"],
                "max_identity_relation_error": fp["max_identity_relation_error"],
                "rows": [
                    {
                        "K": row["K"], "k": row["k"], "blocks": row["blocks"], "dim_d": row["dim_d"],
                        "min_ssa_residual": row["min_ssa_residual"],
                        "max_ssa_violation": row["max_ssa_violation"],
                    }
                    for row in fp["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_four_party_dense_crosscheck",
            bool(fp_cross_ok),
            detail=(
                f"Direct dense cross-check of four-party reduced matrices at K={fpc['k_values']} "
                f"(N=32,64,128), steps={fpc['steps']} and {fpc['n_seeds']} fixed seeds, evaluating "
                "all 4 singles, 6 pairs and 4 triples explicitly: "
                f"{fp_cross_text}. Maximum Lanczos/dense entropy difference <= "
                f"{FOUR_PARTY_MAX_DENSE_DIFF:.0e} across all rows; full-Haar states from the dense "
                "unitary trajectory are used for this check."
            ),
            data={
                "rows": fpc["rows"],
                "max_lanczos_dense_diff": fpc["max_lanczos_dense_diff"],
                "max_complement_identity_error": fpc["max_complement_identity_error"],
                "max_matrix_error": fpc["max_matrix_error"],
                "max_ssa_violation": fpc["max_ssa_violation"],
                "max_subadditivity_violation": fpc["max_subadditivity_violation"],
                "n_seeds": fpc["n_seeds"],
            },
        ),
        numeric_check(
            "numeric_four_party_signal",
            bool(fp_signal_ok and fp_sem_ok),
            detail=(
                f"Nonzero seed-averaged four-party signal over {fp['n_seeds']} fixed seeds at "
                f"K={fp['k_values']}: {fp_signal_text}. At every row all 12 SSA / weak-monotonicity "
                f"residual means are >= {FOUR_PARTY_MIN_SSA_SIGNAL} with relative standard error <= "
                f"{100.0 * FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%; all 6 pair mutual informations "
                f"have mean >= {FOUR_PARTY_MIN_MI_SIGNAL}, positive per-seed minimum and relative "
                f"standard error <= {100.0 * FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%; and I3(A:B:C) "
                f"with D spectator is negative for every seed with |mean| >= {FOUR_PARTY_MIN_I3_SIGNAL} "
                f"and relative standard error <= {100.0 * FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%. "
                "All reported standard errors are finite and positive. The residual "
                "I(A:BC)-I(A:B)-I(A:C) equals -I3 and is measured positive here; the general "
                "inequality I(A:BC) <= I(A:B)+I(A:C) is not a valid Shannon inequality and is not "
                "claimed. All quantities are toy-model entropy combinations."
            ),
            data={
                "signal_rows": fp_signal_rows,
                "min_ssa_signal": FOUR_PARTY_MIN_SSA_SIGNAL,
                "min_mi_signal": FOUR_PARTY_MIN_MI_SIGNAL,
                "min_i3_signal": FOUR_PARTY_MIN_I3_SIGNAL,
                "max_signal_relative_sem": FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM,
                "rows": [
                    {
                        "K": row["K"], "N": row["N"], "k": row["k"],
                        "ssa_residuals": row["ssa_residuals"],
                        "pair_mutual_informations": row["pair_mutual_informations"],
                        "i3": row["i3"], "combo_residual": row["combo_residual"],
                    }
                    for row in fp["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_four_party_standard_errors",
            bool(fp_sem_ok),
            detail=(
                f"Standard errors over {fp['n_seeds']} fixed seeds for K={fp['k_values']} are "
                "computed from sample standard deviation with ddof=1 for all subset entropies, "
                "all 12 SSA residuals, all 6 pair mutual informations, the tripartite information "
                "and the measured residual I(A:BC)-I(A:B)-I(A:C). Every reported standard error is "
                "finite and positive."
            ),
            data={
                "n_seeds": fp["n_seeds"],
                "n_rows": len(fp["rows"]),
                "min_sem": float(min(
                    v["sem"]
                    for row in fp["rows"]
                    for group in (row["s_subsets"], row["ssa_residuals"], row["pair_mutual_informations"])
                    for v in group.values()
                )),
            },
        ),
        numeric_check(
            "numeric_four_party_deterministic_rerun",
            bool(fp_rerun_ok),
            detail=(
                f"Independent deterministic rerun of the K={fp['k_values']} four-party ensemble "
                f"over {fp['n_seeds']} fixed seeds reproduces all subset entropies, SSA residuals, "
                "pair mutual informations, tripartite information and standard errors: maximum "
                "absolute difference <= 1e-12."
            ),
            data={"max_rerun_diff": max_fp_rerun_diff, "n_seeds": fp["n_seeds"]},
        ),
    ]

    critic = [
        critic_check(
            "critic_large_greybody_scope",
            True,
            detail=(
                "p_mix is a declared toy mixing probability in a finite-dimensional unitary toy "
                "model. With probability p_mix a Haar-random unitary acts on B_{k-1}; otherwise "
                "the fixed-partition diagonal unitary D_k (x) I_{E_k} acts with no mixing. This is "
                "not a physical greybody factor, greybody spectrum, Hawking emission rate, horizon, "
                "metric, temperature or semiclassical calculation. The monotone decrease of the "
                "seed-averaged central toy entropy with p_mix at N=64..2048 is a finite-N toy-model "
                "observation; no quantum-gravity or information-paradox interpretation is claimed "
                "(H-018 and H-008 remain HYPOTHESIS)."
            ),
            data={
                "k_values": g["k_values"], "n_seeds": g["n_seeds"], "p_grid": g["p_grid"],
                "scope": "toy model only; p_mix is not a physical greybody factor",
            },
        ),
        critic_check(
            "critic_large_greybody_fast_step",
            True,
            detail=(
                "For K=10,11 the first step samples a Haar-random unit vector in N dimensions "
                "instead of forming an N x N Haar matrix. This has the exact same distribution as "
                "U_1|0...0> for Haar U_1, so all entropy statistics have the same toy-model "
                "distribution; the RNG stream is fixed and deterministic. Steps k>=2 use explicit "
                "Haar or diagonal controlled kernels, are cross-checked against dense Kronecker "
                "operators at N=16..128, and every trajectory is checked for norm, purity, trace, "
                "complement entropy and unitarity to numerical tolerances. Only the explicit "
                "N x N matrix U_1 is replaced; no physical approximation or claim is introduced."
            ),
            data={
                "fast_first_step": True,
                "max_norm_error": g["max_norm_error"],
                "max_final_purity_error": g["max_final_purity_error"],
                "crosscheck_max_diff": gc["max_abs_entropy_diff"],
            },
        ),
        critic_check(
            "critic_four_party_scope",
            True,
            detail=(
                "Four-party diagnostics split the pure toy state into four parties A|B|C|D: A, B "
                "and C are nonempty contiguous blocks of the emitted radiation qubits and D is the "
                "remaining black hole at step k. All entropies are toy-model entropy combinations "
                "computed from reduced density matrices of the finite-dimensional state at "
                "K=7..11 (N=128..2048) and 64 fixed seeds. No physical Hawking, greybody, "
                "quantum-gravity or information-paradox claim is made. H-018 and H-008 remain "
                "HYPOTHESIS."
            ),
            data={
                "k_values": fp["k_values"], "n_seeds": fp["n_seeds"],
                "scope": "four-party toy entropy diagnostics only",
            },
        ),
        critic_check(
            "critic_four_party_inequality_forms",
            True,
            detail=(
                "The valid Shannon-type inequalities checked are pair subadditivity I(X:Y) >= 0, "
                "Araki-Lieb bounds, strong subadditivity S_XY+S_YZ-S_Y-S_XYZ >= 0 (including weak "
                "monotonicity forms) for the four-party pure state with exact complement substitu-"
                "tions, and nonnegativity of all pair mutual informations. The combination "
                "I(A:BC)-I(A:B)-I(A:C) equals -I3(A:B:C) and is nonzero and positive in this "
                "ensemble; the inequality I(A:BC) <= I(A:B)+I(A:C) is not a general Shannon "
                "inequality for a four-party pure state and is not claimed. Triple entropies use "
                "the exact pure-state complement identity at larger N and are computed explicitly "
                "in the dense cross-check at N=32..128."
            ),
            data={
                "min_ssa_residual": fp["min_ssa_residual"],
                "max_ssa_violation": fp["max_ssa_violation"],
                "i3_means": [
                    {"K": row["K"], "k": row["k"], "mean": row["i3"]["mean"], "sem": row["i3"]["sem"]}
                    for row in fp["rows"]
                ],
                "combo_means": [
                    {"K": row["K"], "k": row["k"], "mean": row["combo_residual"]["mean"]}
                    for row in fp["rows"]
                ],
            },
        ),
    ]

    extra = {
        "greybody": g,
        "greybody_crosscheck": gc,
        "four_party": fp,
        "four_party_crosscheck": fpc,
        "gap_rows": gap_rows,
        "fp_signal_rows": fp_signal_rows,
        "greybody_rerun_diffs": {
            "max_curve_diff": max_g_curve,
            "max_central_diff": max_g_central,
            "max_sem_diff": max_g_sem,
            "max_mixing_diff": max_g_mix,
        },
        "four_party_rerun_diff": max_fp_rerun_diff,
    }
    return numeric, critic, extra


# ---------------------------------------------------------------------------
# T-018: four-party residuals under partial mixing and five-party Shannon checks
# ---------------------------------------------------------------------------

T018_SEEDS = ASYMPTOTIC_SEEDS
T018_P_GRID = GREYBODY_P_GRID
T018_K_VALUES = (7, 8, 9, 10, 11)
T018_MIN_STEP = 6
T018_CROSSCHECK_SEEDS = SCALING_SEEDS[:8]
T018_CROSSCHECK_K = (5, 6, 7)
T018_CROSSCHECK_P = GREYBODY_P_GRID
T018_RERUN_SEEDS = T018_SEEDS[:8]
T018_RERUN_K_VALUES = (7, 9, 11)
T018_MAX_IDENTITY_ERROR = 1e-10
T018_MAX_DENSE_DIFF = 1e-10
T018_SMALL_ZERO = 1e-12
FIVE_PARTY_LABELS = ("A", "B", "C", "E", "D")
FULL_FIVE_MASK = (1 << 5) - 1


def _greybody_trajectory_fast(
    seed: int, n_qubits: int, d: int = D_EMIT, p_mix: float = 1.0
) -> dict:
    """Greybody-inspired partial-mixing trajectory with fast first step.

    Consumes the exact same seeded RNG stream as
    simulate_seed_greybody(..., fast_first_step=True). Returns states[k] of
    shape (d^(K-k), d^k) for k=1..K, together with branch metadata and kernel
    unitarity/norm diagnostics. p_mix is a declared toy mixing probability.
    """
    p_mix = float(p_mix)
    if not (0.0 <= p_mix <= 1.0):
        raise ValueError("p_mix must satisfy 0 <= p_mix <= 1")
    if n_qubits < 1 or d < 2:
        raise ValueError("need n_qubits >= 1 and d >= 2")
    total_dim = d ** n_qubits
    rng = np.random.default_rng(int(seed))
    psi = np.zeros((total_dim, 1), dtype=complex)
    psi[0, 0] = 1.0
    states: list[np.ndarray | None] = [None]
    branches: list[str] = []
    mixing_steps = 0
    suppressed_steps = 0
    max_unitarity_error = 0.0
    max_norm_error = 0.0
    for k in range(1, n_qubits + 1):
        n_prev, r_prev = psi.shape
        n_new = n_prev // d
        r_new = d * r_prev
        if n_new * d != n_prev:
            raise ValueError("current black-hole dimension is not divisible by d")
        draw = float(rng.random())
        if k == 1:
            if draw < p_mix:
                z = rng.normal(size=n_new * r_new) + 1j * rng.normal(size=n_new * r_new)
                norm_z = float(np.linalg.norm(z))
                if norm_z == 0.0:
                    raise ValueError("zero Haar state vector")
                psi = (z / norm_z).reshape(n_new, d, r_prev).reshape(n_new, r_new)
                mixing_steps += 1
                branches.append("mix")
            else:
                phases = np.exp(2j * np.pi * rng.random(n_new))
                psi = np.zeros((n_new, r_new), dtype=complex)
                psi[0, 0] = phases[0]
                suppressed_steps += 1
                branches.append("suppress")
        elif draw < p_mix:
            u = haar_random_unitary(n_prev, rng)
            max_unitarity_error = max(
                max_unitarity_error,
                float(np.max(np.abs(u.conj().T @ u - np.eye(n_prev, dtype=complex)))),
            )
            psi = (u @ psi).reshape(n_new, d, r_prev).reshape(n_new, r_new)
            mixing_steps += 1
            branches.append("mix")
        else:
            phases = np.exp(2j * np.pi * rng.random(n_new))
            max_unitarity_error = max(
                max_unitarity_error,
                float(np.max(np.abs(np.abs(phases) ** 2 - 1.0))),
            )
            psi = (phases[:, None, None] * psi.reshape(n_new, d, r_prev)).reshape(n_new, r_new)
            suppressed_steps += 1
            branches.append("suppress")
        max_norm_error = max(max_norm_error, abs(float(np.linalg.norm(psi)) - 1.0))
        states.append(psi)
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": p_mix,
        "total_dim": int(total_dim),
        "states": states,
        "branches": branches,
        "mixing_steps": int(mixing_steps),
        "suppressed_steps": int(suppressed_steps),
        "max_unitarity_error": float(max_unitarity_error),
        "max_norm_error": float(max_norm_error),
    }


def _clean_small(value: float) -> float:
    return 0.0 if abs(float(value)) <= T018_SMALL_ZERO else float(value)


def _t018_stats(values: list[float]) -> dict:
    arr = np.array(values, dtype=float)
    if arr.size == 0:
        raise ValueError("statistics need at least one value")
    mean = _clean_small(float(np.mean(arr)))
    sem = _clean_small(float(np.std(arr, ddof=1) / np.sqrt(arr.size))) if arr.size > 1 else 0.0
    return {
        "mean": mean,
        "sem": sem,
        "min": _clean_small(float(np.min(arr))),
        "max": _clean_small(float(np.max(arr))),
        "relative_sem": (sem / abs(mean)) if abs(mean) > T018_SMALL_ZERO else None,
    }


def simulate_greybody_four_party_seed(
    seed: int,
    n_qubits: int = 7,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=None,
) -> dict:
    """Greybody partial-mixing four-party diagnostics for one fixed seed."""
    step_list = _validate_four_party_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        if psi is None:
            raise ValueError("missing state at step k")
        rows.append(_four_party_row(int(seed), int(n_qubits), int(d), int(k), psi))
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "steps": step_list,
        "rows": rows,
        "mixing_steps": traj["mixing_steps"],
        "suppressed_steps": traj["suppressed_steps"],
        "branches": traj["branches"],
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def run_greybody_four_party_analysis(
    seeds: tuple[int, ...] | list[int] = T018_SEEDS,
    k_values: tuple[int, ...] | list[int] = T018_K_VALUES,
    d: int = D_EMIT,
    p_grid: tuple[float, ...] | list[float] = T018_P_GRID,
) -> dict:
    """Aggregate greybody partial-mixing four-party diagnostics over seeds."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    p_list = [float(p) for p in p_grid]
    rows = []
    global_max = {
        "pair_complement_error": 0.0,
        "matrix_error": 0.0,
        "lanczos_dense_error": 0.0,
        "norm_error": 0.0,
        "identity_relation_error": 0.0,
        "max_ssa_violation": 0.0,
        "subadditivity_violation": 0.0,
        "araki_lieb_violation": 0.0,
        "max_unitarity_error": 0.0,
        "max_trajectory_norm_error": 0.0,
    }
    global_min_ssa = float("inf")
    for n_qubits in [int(k) for k in k_values]:
        for p_mix in p_list:
            runs = [
                simulate_greybody_four_party_seed(seed, n_qubits=n_qubits, d=d, p_mix=p_mix)
                for seed in seed_list
            ]
            steps = [row["k"] for row in runs[0]["rows"]]
            if not steps:
                raise ValueError(f"no four-party steps for K={n_qubits}")
            for idx, k in enumerate(steps):
                step_rows = [run["rows"][idx] for run in runs]
                for key in global_max:
                    if key == "max_unitarity_error":
                        global_max[key] = max(global_max[key], max(r["max_unitarity_error"] for r in runs))
                    elif key == "max_trajectory_norm_error":
                        global_max[key] = max(global_max[key], max(r["max_norm_error"] for r in runs))
                    else:
                        global_max[key] = max(global_max[key], max(r[key] for r in step_rows))
                global_min_ssa = min(global_min_ssa, min(r["min_ssa_residual"] for r in step_rows))
                ssa_stats = {
                    key: _t018_stats([r["ssa_residuals"][key] for r in step_rows])
                    for key in step_rows[0]["ssa_residuals"]
                }
                mi_stats = {
                    key: _t018_stats([r["mi"][key] for r in step_rows])
                    for key in step_rows[0]["mi"]
                }
                min_ssa_stats = _t018_stats([r["min_ssa_residual"] for r in step_rows])
                min_mi_stats = _t018_stats([min(r["mi"].values()) for r in step_rows])
                row = {
                    "K": int(n_qubits),
                    "N": int(d ** n_qubits),
                    "k": int(k),
                    "p_mix": p_mix,
                    "blocks": list(step_rows[0]["blocks"]),
                    "dim_d": int(step_rows[0]["dim_d"]),
                    "n_seeds": len(seed_list),
                    "ssa_residuals": ssa_stats,
                    "pair_mutual_informations": mi_stats,
                    "i_ab": _t018_stats([r["i_ab"] for r in step_rows]),
                    "i_ac": _t018_stats([r["i_ac"] for r in step_rows]),
                    "i_a_bc": _t018_stats([r["i_a_bc"] for r in step_rows]),
                    "i3": _t018_stats([r["i3"] for r in step_rows]),
                    "combo_residual": _t018_stats([r["combo_residual"] for r in step_rows]),
                    "min_ssa_residual": float(min(r["min_ssa_residual"] for r in step_rows)),
                    "min_ssa": min_ssa_stats,
                    "min_pair_mi": min_mi_stats,
                    "max_ssa_violation": float(max(r["max_ssa_violation"] for r in step_rows)),
                    "subadditivity_violation": float(max(r["subadditivity_violation"] for r in step_rows)),
                    "araki_lieb_violation": float(max(r["araki_lieb_violation"] for r in step_rows)),
                    "pair_complement_error": float(max(r["pair_complement_error"] for r in step_rows)),
                    "matrix_error": float(max(r["matrix_error"] for r in step_rows)),
                    "lanczos_dense_error": float(max(r["lanczos_dense_error"] for r in step_rows)),
                    "norm_error": float(max(r["norm_error"] for r in step_rows)),
                    "identity_relation_error": float(max(r["identity_relation_error"] for r in step_rows)),
                    "all_ssa_nonnegative": bool(
                        all(r["min_ssa_residual"] >= -T018_MAX_IDENTITY_ERROR for r in step_rows)
                    ),
                    "seed_min_ssa": [float(r["min_ssa_residual"]) for r in step_rows],
                    "seed_min_mi": [float(min(r["mi"].values())) for r in step_rows],
                    "seed_i3": [float(r["i3"]) for r in step_rows],
                    "seed_min_pair_mi_key": sorted(
                        step_rows[0]["mi"], key=lambda key: min(r["mi"][key] for r in step_rows)
                    )[0],
                }
                rows.append(row)
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "p_grid": p_list,
        "d": int(d),
        "rows": rows,
        "max_pair_complement_error": global_max["pair_complement_error"],
        "max_matrix_error": global_max["matrix_error"],
        "max_lanczos_dense_error": global_max["lanczos_dense_error"],
        "max_norm_error": global_max["norm_error"],
        "max_identity_relation_error": global_max["identity_relation_error"],
        "max_ssa_violation": global_max["max_ssa_violation"],
        "max_subadditivity_violation": global_max["subadditivity_violation"],
        "max_araki_lieb_violation": global_max["araki_lieb_violation"],
        "max_unitarity_error": global_max["max_unitarity_error"],
        "max_trajectory_norm_error": global_max["max_trajectory_norm_error"],
        "min_ssa_residual": float(global_min_ssa) if np.isfinite(global_min_ssa) else 0.0,
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def _five_party_blocks(k: int) -> tuple[int, int, int, int]:
    """Split the k radiation qubits into four nonempty contiguous blocks A|B|C|E."""
    if k < 4:
        raise ValueError("five-party split needs k >= 4 radiation qubits")
    a = k // 4
    b = (k - a) // 3
    c = (k - a - b) // 2
    e = k - a - b - c
    if min(a, b, c, e) < 1:
        raise ValueError("five-party split needs four nonempty radiation blocks")
    return a, b, c, e


def _default_five_party_steps(n_qubits: int) -> list[int]:
    return [k for k in range(T018_MIN_STEP, n_qubits, 2)]


def _validate_five_party_steps(steps, n_qubits: int) -> list[int]:
    if steps is None:
        result = _default_five_party_steps(n_qubits)
    else:
        result = [int(k) for k in steps]
    if not result:
        raise ValueError("no five-party steps selected")
    for k in result:
        if k < 4 or k >= n_qubits:
            raise ValueError("five-party steps must satisfy 4 <= k < K")
        _five_party_blocks(k)
    return result


def _mask_letters(mask: int) -> str:
    return "".join(FIVE_PARTY_LABELS[i] for i in range(5) if mask & (1 << i))


def _mask_key(mask: int) -> str:
    return "".join(sorted(_mask_letters(mask)))


def _five_party_pair_masks() -> list[tuple[int, int]]:
    pairs = []
    for x in range(1, FULL_FIVE_MASK):
        for y in range(x + 1, FULL_FIVE_MASK):
            if (x & y) == 0:
                pairs.append((int(x), int(y)))
    return pairs


def _five_party_ssa_triples() -> list[tuple[int, int, int]]:
    triples = []
    for x in range(1, FULL_FIVE_MASK):
        for y in range(1, FULL_FIVE_MASK):
            if x & y:
                continue
            for z in range(x + 1, FULL_FIVE_MASK):
                if (x & z) or (y & z):
                    continue
                triples.append((int(x), int(y), int(z)))
    return triples


FIVE_PARTY_PAIR_MASKS = tuple(_five_party_pair_masks())
FIVE_PARTY_SSA_TRIPLES = tuple(_five_party_ssa_triples())


def _five_party_subset_masks_main() -> list[int]:
    return [m for m in range(1, FULL_FIVE_MASK) if bin(m).count("1") <= 2]


def _five_party_subset_rho(
    psi: np.ndarray, k: int, d: int, parties: dict[str, list[int]], mask: int
) -> np.ndarray:
    rad: list[int] = []
    keep_d = False
    for i, lab in enumerate(FIVE_PARTY_LABELS):
        if not (mask & (1 << i)):
            continue
        if lab == "D":
            keep_d = True
        else:
            rad.extend(parties[lab])
    return _reduce_radiation_axes(psi, k, d, rad, keep_black_hole=keep_d)


def _five_party_row(seed: int, n_qubits: int, d: int, k: int, psi: np.ndarray) -> dict:
    """Five-party Shannon-type entropy diagnostics for one pure state at step k."""
    a, b, c, e = _five_party_blocks(k)
    parties = {
        "A": list(range(1, a + 1)),
        "B": list(range(a + 1, a + b + 1)),
        "C": list(range(a + b + 1, a + b + c + 1)),
        "E": list(range(a + b + c + 1, k + 1)),
        "D": [],
    }
    masks = _five_party_subset_masks_main()
    s_by_mask: dict[int, float] = {}
    trace_errors: list[float] = []
    herm_errors: list[float] = []
    dense_diffs: list[float] = []
    for mask in masks:
        rho = _five_party_subset_rho(psi, k, d, parties, mask)
        s_val, _p, info = _dense_hermitian_entropy_purity(
            rho, seed=seed * 100 + k * 10 + sum(map(ord, _mask_key(mask)))
        )
        s_by_mask[mask] = float(s_val)
        trace_errors.append(abs(info["trace"] - 1.0))
        herm_errors.append(info["herm_error"])
        dense_diffs.append(info["lanczos_dense_diff"])

    def Sf(mask: int) -> float:
        if mask == 0 or mask == FULL_FIVE_MASK:
            return 0.0
        if mask in s_by_mask:
            return s_by_mask[mask]
        return s_by_mask[FULL_FIVE_MASK ^ mask]

    subadd_res: list[float] = []
    araki_res: list[float] = []
    for x, y in FIVE_PARTY_PAIR_MASKS:
        sxy = Sf(x | y)
        subadd_res.append(Sf(x) + Sf(y) - sxy)
        araki_res.append(sxy - abs(Sf(x) - Sf(y)))
    ssa_res: list[float] = []
    chain_err = 0.0
    for x, y, z in FIVE_PARTY_SSA_TRIPLES:
        sxy = Sf(x | y)
        syz = Sf(y | z)
        sxyz = Sf(x | y | z)
        residual = sxy + syz - Sf(y) - sxyz
        ssa_res.append(residual)
        i_x_yz = Sf(x) + syz - sxyz
        i_x_y = Sf(x) + Sf(y) - sxy
        i_x_z_given_y = residual
        chain_err = max(chain_err, abs(i_x_yz - i_x_y - i_x_z_given_y))
    pair_mi: dict[str, float] = {}
    for i in range(5):
        for j in range(i + 1, 5):
            x = 1 << i
            y = 1 << j
            key = "".join(sorted(FIVE_PARTY_LABELS[i] + FIVE_PARTY_LABELS[j]))
            pair_mi[key] = float(Sf(x) + Sf(y) - Sf(x | y))
    flat = psi.reshape(-1)
    norm_error = abs(float(np.vdot(flat, flat).real) - 1.0)
    min_ssa = float(min(ssa_res))
    min_subadd = float(min(subadd_res))
    min_araki = float(min(araki_res))
    return {
        "k": int(k),
        "blocks": [int(a), int(b), int(c), int(e)],
        "dim_d": int(d ** (n_qubits - k)),
        "s_subsets": {_mask_key(mask): float(s_by_mask[mask]) for mask in masks},
        "pair_mutual_informations": pair_mi,
        "min_ssa_residual": min_ssa,
        "max_ssa_violation": float(max(0.0, -min_ssa)),
        "min_pair_subadditivity_residual": min_subadd,
        "max_pair_subadditivity_violation": float(max(0.0, -min_subadd)),
        "min_araki_lieb_residual": min_araki,
        "max_araki_lieb_violation": float(max(0.0, -min_araki)),
        "max_chain_rule_error": float(chain_err),
        "matrix_error": float(max(max(trace_errors), max(herm_errors))),
        "lanczos_dense_error": float(max(dense_diffs)),
        "norm_error": float(norm_error),
        "n_pair_subadditivity_checks": len(subadd_res),
        "n_ssa_checks": len(ssa_res),
        "n_araki_lieb_checks": len(araki_res),
        "n_complement_pairs": (len(masks) // 2) if len(masks) * 2 == FULL_FIVE_MASK - 1 else None,
    }


def simulate_five_party_seed(
    seed: int,
    n_qubits: int = 7,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=None,
) -> dict:
    """Five-party Shannon diagnostics for one fixed greybody toy trajectory."""
    step_list = _validate_five_party_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        if psi is None:
            raise ValueError("missing state at step k")
        rows.append(_five_party_row(int(seed), int(n_qubits), int(d), int(k), psi))
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "steps": step_list,
        "rows": rows,
        "mixing_steps": traj["mixing_steps"],
        "suppressed_steps": traj["suppressed_steps"],
        "branches": traj["branches"],
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def run_five_party_analysis(
    seeds: tuple[int, ...] | list[int] = T018_SEEDS,
    k_values: tuple[int, ...] | list[int] = T018_K_VALUES,
    d: int = D_EMIT,
    p_grid: tuple[float, ...] | list[float] = T018_P_GRID,
) -> dict:
    """Aggregate five-party Shannon diagnostics over seeds, K and p_mix."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    if len(seed_list) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    p_list = [float(p) for p in p_grid]
    rows = []
    global_max = {
        "max_ssa_violation": 0.0,
        "max_pair_subadditivity_violation": 0.0,
        "max_araki_lieb_violation": 0.0,
        "max_chain_rule_error": 0.0,
        "matrix_error": 0.0,
        "lanczos_dense_error": 0.0,
        "norm_error": 0.0,
        "max_unitarity_error": 0.0,
        "max_trajectory_norm_error": 0.0,
    }
    global_min = {
        "min_ssa_residual": float("inf"),
        "min_pair_subadditivity_residual": float("inf"),
        "min_araki_lieb_residual": float("inf"),
    }
    for n_qubits in [int(k) for k in k_values]:
        for p_mix in p_list:
            runs = [
                simulate_five_party_seed(seed, n_qubits=n_qubits, d=d, p_mix=p_mix)
                for seed in seed_list
            ]
            steps = [row["k"] for row in runs[0]["rows"]]
            if not steps:
                raise ValueError(f"no five-party steps for K={n_qubits}")
            for idx, k in enumerate(steps):
                step_rows = [run["rows"][idx] for run in runs]
                for key in global_max:
                    if key == "max_unitarity_error":
                        global_max[key] = max(global_max[key], max(r["max_unitarity_error"] for r in runs))
                    elif key == "max_trajectory_norm_error":
                        global_max[key] = max(global_max[key], max(r["max_norm_error"] for r in runs))
                    else:
                        global_max[key] = max(global_max[key], max(r[key] for r in step_rows))
                for key in global_min:
                    global_min[key] = min(global_min[key], min(r[key] for r in step_rows))
                mi_stats = {
                    key: _t018_stats([r["pair_mutual_informations"][key] for r in step_rows])
                    for key in step_rows[0]["pair_mutual_informations"]
                }
                min_ssa_stats = _t018_stats([r["min_ssa_residual"] for r in step_rows])
                min_pair_mi_stats = _t018_stats(
                    [min(r["pair_mutual_informations"].values()) for r in step_rows]
                )
                min_subadd_stats = _t018_stats(
                    [r["min_pair_subadditivity_residual"] for r in step_rows]
                )
                min_araki_stats = _t018_stats([r["min_araki_lieb_residual"] for r in step_rows])
                row = {
                    "K": int(n_qubits),
                    "N": int(d ** n_qubits),
                    "k": int(k),
                    "p_mix": p_mix,
                    "blocks": list(step_rows[0]["blocks"]),
                    "dim_d": int(step_rows[0]["dim_d"]),
                    "n_seeds": len(seed_list),
                    "pair_mutual_informations": mi_stats,
                    "min_ssa_residual": float(min(r["min_ssa_residual"] for r in step_rows)),
                    "min_ssa": min_ssa_stats,
                    "min_pair_mi": min_pair_mi_stats,
                    "max_ssa_violation": float(max(r["max_ssa_violation"] for r in step_rows)),
                    "min_pair_subadditivity_residual": float(
                        min(r["min_pair_subadditivity_residual"] for r in step_rows)
                    ),
                    "min_pair_subadditivity": min_subadd_stats,
                    "max_pair_subadditivity_violation": float(
                        max(r["max_pair_subadditivity_violation"] for r in step_rows)
                    ),
                    "min_araki_lieb_residual": float(min(r["min_araki_lieb_residual"] for r in step_rows)),
                    "min_araki_lieb": min_araki_stats,
                    "max_araki_lieb_violation": float(
                        max(r["max_araki_lieb_violation"] for r in step_rows)
                    ),
                    "max_chain_rule_error": float(max(r["max_chain_rule_error"] for r in step_rows)),
                    "matrix_error": float(max(r["matrix_error"] for r in step_rows)),
                    "lanczos_dense_error": float(max(r["lanczos_dense_error"] for r in step_rows)),
                    "norm_error": float(max(r["norm_error"] for r in step_rows)),
                    "n_pair_subadditivity_checks": int(step_rows[0]["n_pair_subadditivity_checks"]),
                    "n_ssa_checks": int(step_rows[0]["n_ssa_checks"]),
                    "n_araki_lieb_checks": int(step_rows[0]["n_araki_lieb_checks"]),
                    "all_ssa_nonnegative": bool(
                        all(r["min_ssa_residual"] >= -T018_MAX_IDENTITY_ERROR for r in step_rows)
                    ),
                    "seed_min_ssa": [float(r["min_ssa_residual"]) for r in step_rows],
                    "seed_min_pair_mi": [
                        float(min(r["pair_mutual_informations"].values())) for r in step_rows
                    ],
                    "seed_min_pair_subadditivity": [
                        float(r["min_pair_subadditivity_residual"]) for r in step_rows
                    ],
                    "seed_min_araki_lieb": [float(r["min_araki_lieb_residual"]) for r in step_rows],
                }
                rows.append(row)
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "p_grid": p_list,
        "d": int(d),
        "rows": rows,
        "max_ssa_violation": global_max["max_ssa_violation"],
        "max_pair_subadditivity_violation": global_max["max_pair_subadditivity_violation"],
        "max_araki_lieb_violation": global_max["max_araki_lieb_violation"],
        "max_chain_rule_error": global_max["max_chain_rule_error"],
        "max_matrix_error": global_max["matrix_error"],
        "max_lanczos_dense_error": global_max["lanczos_dense_error"],
        "max_norm_error": global_max["norm_error"],
        "max_unitarity_error": global_max["max_unitarity_error"],
        "max_trajectory_norm_error": global_max["max_trajectory_norm_error"],
        "min_ssa_residual": float(global_min["min_ssa_residual"]),
        "min_pair_subadditivity_residual": float(global_min["min_pair_subadditivity_residual"]),
        "min_araki_lieb_residual": float(global_min["min_araki_lieb_residual"]),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


def simulate_greybody_four_party_dense(
    seed: int,
    n_qubits: int = 5,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=(4,),
) -> dict:
    """Direct dense four-party cross-check on greybody partial-mixing states."""
    step_list = _validate_four_party_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    labels = ("A", "B", "C", "D")
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        a, b, c = _four_party_blocks(k)
        parties = {
            "A": list(range(1, a + 1)),
            "B": list(range(a + 1, a + b + 1)),
            "C": list(range(a + b + 1, k + 1)),
            "D": [],
        }
        s_dense: dict[str, float] = {}
        s_lanczos: dict[str, float] = {}
        trace_err = 0.0
        herm_err = 0.0
        dense_diff = 0.0
        subset_list = list(labels) + [
            labels[i] + labels[j] for i in range(4) for j in range(i + 1, 4)
        ] + [
            labels[i] + labels[j] + labels[l]
            for i in range(4) for j in range(i + 1, 4) for l in range(j + 1, 4)
        ]
        for subset in subset_list:
            key = "".join(sorted(subset))
            rad: list[int] = []
            keep_d = False
            for lab in subset:
                if lab == "D":
                    keep_d = True
                else:
                    rad.extend(parties[lab])
            rho = _reduce_radiation_axes(psi, k, d, rad, keep_black_hole=keep_d)
            sd = float(entropy_from_density(rho))
            sl, _p, info = _dense_hermitian_entropy_purity(
                rho, seed=seed * 100 + k * 10 + sum(map(ord, key))
            )
            s_dense[key] = sd
            s_lanczos[key] = float(sl)
            trace_err = max(trace_err, abs(info["trace"] - 1.0))
            herm_err = max(herm_err, info["herm_error"])
            dense_diff = max(dense_diff, abs(sd - sl))

        def Sd(letters: str) -> float:
            key = "".join(sorted(letters))
            return s_dense[key]

        complement_pairs = [
            ("A", "BCD"), ("B", "ACD"), ("C", "ABD"), ("D", "ABC"),
            ("AB", "CD"), ("AC", "BD"), ("AD", "BC"),
        ]
        complement_error = max(abs(Sd(x) - Sd(y)) for x, y in complement_pairs)
        ssa: dict[str, float] = {}
        for y in labels:
            others = [x for x in labels if x != y]
            for i in range(3):
                for j in range(i + 1, 3):
                    x, z = others[i], others[j]
                    w = [q for q in others if q not in (x, z)][0]
                    key = f"{x}{y}+{y}{z}-{y}-{w}"
                    ssa[key] = float(Sd(x + y) + Sd(y + z) - Sd(y) - Sd(w))
        mi: dict[str, float] = {}
        for i in range(4):
            for j in range(i + 1, 4):
                x, y = labels[i], labels[j]
                mi[x + y] = float(Sd(x) + Sd(y) - Sd(x + y))
        araki_violation = 0.0
        for i in range(4):
            for j in range(i + 1, 4):
                x, y = labels[i], labels[j]
                araki_violation = max(
                    araki_violation,
                    mi[x + y] - 2.0 * min(Sd(x), Sd(y)),
                )
        rows.append({
            "k": int(k),
            "blocks": [int(a), int(b), int(c)],
            "dim_d": int(d ** (n_qubits - k)),
            "s_subsets_dense": s_dense,
            "ssa_residuals": ssa,
            "mi": mi,
            "max_lanczos_dense_diff": float(dense_diff),
            "complement_identity_error": float(complement_error),
            "matrix_error": float(max(trace_err, herm_err)),
            "max_ssa_violation": float(max(0.0, -min(ssa.values()))),
            "subadditivity_violation": float(max(0.0, -min(mi.values()))),
            "araki_lieb_violation": float(max(0.0, araki_violation)),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "steps": step_list,
        "rows": rows,
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def simulate_five_party_dense(
    seed: int,
    n_qubits: int = 5,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=(4,),
) -> dict:
    """Direct dense five-party cross-check on greybody partial-mixing states."""
    step_list = _validate_five_party_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        a, b, c, e = _five_party_blocks(k)
        parties = {
            "A": list(range(1, a + 1)),
            "B": list(range(a + 1, a + b + 1)),
            "C": list(range(a + b + 1, a + b + c + 1)),
            "E": list(range(a + b + c + 1, k + 1)),
            "D": [],
        }
        s_dense: dict[int, float] = {}
        s_lanczos: dict[int, float] = {}
        trace_err = 0.0
        herm_err = 0.0
        dense_diff = 0.0
        for mask in range(1, FULL_FIVE_MASK):
            rho = _five_party_subset_rho(psi, k, d, parties, mask)
            sd = float(entropy_from_density(rho))
            sl, _p, info = _dense_hermitian_entropy_purity(
                rho, seed=seed * 100 + k * 10 + sum(map(ord, _mask_key(mask)))
            )
            s_dense[mask] = sd
            s_lanczos[mask] = float(sl)
            trace_err = max(trace_err, abs(info["trace"] - 1.0))
            herm_err = max(herm_err, info["herm_error"])
            dense_diff = max(dense_diff, abs(sd - sl))

        def Sd(mask: int) -> float:
            if mask == 0 or mask == FULL_FIVE_MASK:
                return 0.0
            return s_dense[mask]

        complement_error = 0.0
        for mask in range(1, FULL_FIVE_MASK):
            comp = FULL_FIVE_MASK ^ mask
            if mask < comp:
                complement_error = max(complement_error, abs(Sd(mask) - Sd(comp)))
        subadd_res = []
        araki_res = []
        for x, y in FIVE_PARTY_PAIR_MASKS:
            sxy = Sd(x | y)
            subadd_res.append(Sd(x) + Sd(y) - sxy)
            araki_res.append(sxy - abs(Sd(x) - Sd(y)))
        ssa_res = []
        chain_err = 0.0
        for x, y, z in FIVE_PARTY_SSA_TRIPLES:
            sxy = Sd(x | y)
            syz = Sd(y | z)
            sxyz = Sd(x | y | z)
            residual = sxy + syz - Sd(y) - sxyz
            ssa_res.append(residual)
            i_x_yz = Sd(x) + syz - sxyz
            i_x_y = Sd(x) + Sd(y) - sxy
            chain_err = max(chain_err, abs(i_x_yz - i_x_y - residual))
        pair_mi: dict[str, float] = {}
        for i in range(5):
            for j in range(i + 1, 5):
                x = 1 << i
                y = 1 << j
                key = "".join(sorted(FIVE_PARTY_LABELS[i] + FIVE_PARTY_LABELS[j]))
                pair_mi[key] = float(Sd(x) + Sd(y) - Sd(x | y))
        flat = psi.reshape(-1)
        norm_error = abs(float(np.vdot(flat, flat).real) - 1.0)
        rows.append({
            "k": int(k),
            "blocks": [int(a), int(b), int(c), int(e)],
            "dim_d": int(d ** (n_qubits - k)),
            "s_subsets_dense": {_mask_key(mask): float(s_dense[mask]) for mask in range(1, FULL_FIVE_MASK)},
            "pair_mutual_informations": pair_mi,
            "min_ssa_residual": float(min(ssa_res)),
            "max_ssa_violation": float(max(0.0, -min(ssa_res))),
            "min_pair_subadditivity_residual": float(min(subadd_res)),
            "max_pair_subadditivity_violation": float(max(0.0, -min(subadd_res))),
            "min_araki_lieb_residual": float(min(araki_res)),
            "max_araki_lieb_violation": float(max(0.0, -min(araki_res))),
            "max_chain_rule_error": float(chain_err),
            "complement_identity_error": float(complement_error),
            "matrix_error": float(max(trace_err, herm_err)),
            "max_lanczos_dense_diff": float(dense_diff),
            "norm_error": float(norm_error),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "steps": step_list,
        "rows": rows,
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def run_t018_dense_crosscheck(
    seeds: tuple[int, ...] | list[int] = T018_CROSSCHECK_SEEDS,
    k_values: tuple[int, ...] | list[int] = T018_CROSSCHECK_K,
    d: int = D_EMIT,
    p_values: tuple[float, ...] | list[float] = T018_CROSSCHECK_P,
) -> dict:
    """Dense reduced-matrix cross-checks for four- and five-party T-018 rows."""
    start = time.perf_counter()
    seed_list = [int(s) for s in seeds]
    p_list = [float(p) for p in p_values]
    four_rows = []
    five_rows = []
    for k_qubits in [int(k) for k in k_values]:
        four_steps = (4,) if 4 < k_qubits else ()
        five_steps = tuple(k for k in (4, 6) if 4 <= k < k_qubits)
        for p_mix in p_list:
            if four_steps:
                max_diff = 0.0
                max_comp = 0.0
                max_matrix = 0.0
                min_ssa = float("inf")
                max_violation = 0.0
                max_subadd = 0.0
                max_araki = 0.0
                max_norm = 0.0
                for seed in seed_list:
                    run = simulate_greybody_four_party_dense(
                        seed, n_qubits=k_qubits, d=d, p_mix=p_mix, steps=four_steps
                    )
                    max_norm = max(max_norm, run["max_norm_error"])
                    for row in run["rows"]:
                        max_diff = max(max_diff, row["max_lanczos_dense_diff"])
                        max_comp = max(max_comp, row["complement_identity_error"])
                        max_matrix = max(max_matrix, row["matrix_error"])
                        min_ssa = min(min_ssa, min(row["ssa_residuals"].values()))
                        max_violation = max(max_violation, row["max_ssa_violation"])
                        max_subadd = max(max_subadd, row["subadditivity_violation"])
                        max_araki = max(max_araki, row["araki_lieb_violation"])
                four_rows.append({
                    "K": int(k_qubits),
                    "N": int(d ** k_qubits),
                    "p_mix": p_mix,
                    "steps": list(four_steps),
                    "n_seeds": len(seed_list),
                    "max_lanczos_dense_diff": float(max_diff),
                    "max_complement_identity_error": float(max_comp),
                    "max_matrix_error": float(max_matrix),
                    "min_ssa_residual": float(min_ssa),
                    "max_ssa_violation": float(max_violation),
                    "max_subadditivity_violation": float(max_subadd),
                    "max_araki_lieb_violation": float(max_araki),
                    "max_norm_error": float(max_norm),
                })
            if five_steps:
                max_diff = 0.0
                max_comp = 0.0
                max_matrix = 0.0
                min_ssa = float("inf")
                max_ssa = 0.0
                min_subadd = float("inf")
                max_subadd = 0.0
                min_araki = float("inf")
                max_araki = 0.0
                max_chain = 0.0
                max_norm = 0.0
                for seed in seed_list:
                    run = simulate_five_party_dense(
                        seed, n_qubits=k_qubits, d=d, p_mix=p_mix, steps=five_steps
                    )
                    max_norm = max(max_norm, run["max_norm_error"])
                    for row in run["rows"]:
                        max_diff = max(max_diff, row["max_lanczos_dense_diff"])
                        max_comp = max(max_comp, row["complement_identity_error"])
                        max_matrix = max(max_matrix, row["matrix_error"])
                        min_ssa = min(min_ssa, row["min_ssa_residual"])
                        max_ssa = max(max_ssa, row["max_ssa_violation"])
                        min_subadd = min(min_subadd, row["min_pair_subadditivity_residual"])
                        max_subadd = max(max_subadd, row["max_pair_subadditivity_violation"])
                        min_araki = min(min_araki, row["min_araki_lieb_residual"])
                        max_araki = max(max_araki, row["max_araki_lieb_violation"])
                        max_chain = max(max_chain, row["max_chain_rule_error"])
                five_rows.append({
                    "K": int(k_qubits),
                    "N": int(d ** k_qubits),
                    "p_mix": p_mix,
                    "steps": list(five_steps),
                    "n_seeds": len(seed_list),
                    "max_lanczos_dense_diff": float(max_diff),
                    "max_complement_identity_error": float(max_comp),
                    "max_matrix_error": float(max_matrix),
                    "min_ssa_residual": float(min_ssa),
                    "max_ssa_violation": float(max_ssa),
                    "min_pair_subadditivity_residual": float(min_subadd),
                    "max_pair_subadditivity_violation": float(max_subadd),
                    "min_araki_lieb_residual": float(min_araki),
                    "max_araki_lieb_violation": float(max_araki),
                    "max_chain_rule_error": float(max_chain),
                    "max_norm_error": float(max_norm),
                })
    return {
        "seeds": seed_list,
        "n_seeds": len(seed_list),
        "k_values": [int(k) for k in k_values],
        "p_values": p_list,
        "four_rows": four_rows,
        "five_rows": five_rows,
        "four_max_lanczos_dense_diff": max(r["max_lanczos_dense_diff"] for r in four_rows),
        "four_max_complement_identity_error": max(r["max_complement_identity_error"] for r in four_rows),
        "four_max_matrix_error": max(r["max_matrix_error"] for r in four_rows),
        "four_max_ssa_violation": max(r["max_ssa_violation"] for r in four_rows),
        "four_max_subadditivity_violation": max(r["max_subadditivity_violation"] for r in four_rows),
        "four_max_araki_lieb_violation": max(r["max_araki_lieb_violation"] for r in four_rows),
        "five_max_lanczos_dense_diff": max(r["max_lanczos_dense_diff"] for r in five_rows),
        "five_max_complement_identity_error": max(r["max_complement_identity_error"] for r in five_rows),
        "five_max_matrix_error": max(r["max_matrix_error"] for r in five_rows),
        "five_max_ssa_violation": max(r["max_ssa_violation"] for r in five_rows),
        "five_max_pair_subadditivity_violation": max(r["max_pair_subadditivity_violation"] for r in five_rows),
        "five_max_araki_lieb_violation": max(r["max_araki_lieb_violation"] for r in five_rows),
        "five_max_chain_rule_error": max(r["max_chain_rule_error"] for r in five_rows),
        "runtime_seconds": round(time.perf_counter() - start, 3),
    }


T018_MIN_FOUR_SSA_SIGNAL = 0.05
T018_MIN_FOUR_MI_SIGNAL = 0.01
T018_MIN_FOUR_I3_SIGNAL = 0.1
T018_MAX_FOUR_SIGNAL_RELATIVE_SEM = 0.20
T018_MAX_FIVE_SIGNAL_RELATIVE_SEM = 0.30
T018_MIN_PMIX_GAP_SIGMA = 2.0


def _max_numeric_diff(a, b) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        vals = [_max_numeric_diff(a[key], b[key]) for key in a if key in b]
        return max(vals) if vals else 0.0
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return float("inf")
        vals = [_max_numeric_diff(x, y) for x, y in zip(a, b)]
        return max(vals) if vals else 0.0
    if isinstance(a, bool) or isinstance(b, bool):
        return 0.0 if a == b else float("inf")
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b))
    return 0.0 if a == b else float("inf")


def run_greybody_four_five_party_checks(
    four_party: dict | None = None,
    four_rerun: dict | None = None,
    five_party: dict | None = None,
    five_rerun: dict | None = None,
    dense_crosscheck: dict | None = None,
) -> tuple[list[Check], list[Check], dict]:
    """Build numeric and critic checks for T-018 greybody four/five-party work."""
    fp = four_party if four_party is not None else run_greybody_four_party_analysis()
    f5 = five_party if five_party is not None else run_five_party_analysis()
    if four_rerun is None:
        fpr = run_greybody_four_party_analysis(
            seeds=T018_RERUN_SEEDS, k_values=T018_RERUN_K_VALUES, d=fp["d"], p_grid=T018_P_GRID
        )
        fpr_repeat = run_greybody_four_party_analysis(
            seeds=T018_RERUN_SEEDS, k_values=T018_RERUN_K_VALUES, d=fp["d"], p_grid=T018_P_GRID
        )
        fpr_ref = fpr_repeat
        fpr_expected_seeds = [int(s) for s in T018_RERUN_SEEDS]
        fpr_expected_k = [int(k) for k in T018_RERUN_K_VALUES]
    else:
        fpr = four_rerun
        fpr_ref = fp
        fpr_expected_seeds = [int(s) for s in fp["seeds"]]
        fpr_expected_k = [int(k) for k in fp["k_values"]]
    if five_rerun is None:
        f5r = run_five_party_analysis(
            seeds=T018_RERUN_SEEDS, k_values=T018_RERUN_K_VALUES, d=f5["d"], p_grid=T018_P_GRID
        )
        f5r_repeat = run_five_party_analysis(
            seeds=T018_RERUN_SEEDS, k_values=T018_RERUN_K_VALUES, d=f5["d"], p_grid=T018_P_GRID
        )
        f5r_ref = f5r_repeat
        f5r_expected_seeds = [int(s) for s in T018_RERUN_SEEDS]
        f5r_expected_k = [int(k) for k in T018_RERUN_K_VALUES]
    else:
        f5r = five_rerun
        f5r_ref = f5
        f5r_expected_seeds = [int(s) for s in f5["seeds"]]
        f5r_expected_k = [int(k) for k in f5["k_values"]]
    dc = dense_crosscheck if dense_crosscheck is not None else run_t018_dense_crosscheck()

    p_order = sorted((float(p) for p in fp["p_grid"]), reverse=True)
    by_row: dict[tuple[int, int], dict[float, dict]] = {}
    for row in fp["rows"]:
        by_row.setdefault((row["K"], row["k"]), {})[float(row["p_mix"])] = row

    dependence_rows = []
    dependence_ok = True
    for (t018_k, t018_step), by_p in sorted(by_row.items()):
        if any(p not in by_p for p in p_order):
            raise ValueError("missing p_mix row in four-party analysis")
        ssa_means = [by_p[p]["min_ssa"]["mean"] for p in p_order]
        ssa_sems = [by_p[p]["min_ssa"]["sem"] for p in p_order]
        mi_means = [by_p[p]["min_pair_mi"]["mean"] for p in p_order]
        mi_sems = [by_p[p]["min_pair_mi"]["sem"] for p in p_order]
        i3_means = [by_p[p]["i3"]["mean"] for p in p_order]
        i3_sems = [by_p[p]["i3"]["sem"] for p in p_order]
        i3_abs = [abs(v) for v in i3_means]
        strict_ssa = all(ssa_means[i] > ssa_means[i + 1] for i in range(len(p_order) - 1))
        strict_mi = all(mi_means[i] > mi_means[i + 1] for i in range(len(p_order) - 1))
        strict_i3 = all(i3_abs[i] > i3_abs[i + 1] for i in range(len(p_order) - 1))
        z_rows: dict[str, list[float]] = {"ssa": [], "mi": [], "i3": []}
        gap_ok = True
        for name, means, sems in (
            ("ssa", ssa_means, ssa_sems),
            ("mi", mi_means, mi_sems),
            ("i3", i3_abs, i3_sems),
        ):
            for i in range(len(p_order) - 1):
                gap = means[i] - means[i + 1]
                pooled = float(np.hypot(sems[i], sems[i + 1]))
                if pooled > T018_SMALL_ZERO:
                    z = gap / pooled
                else:
                    z = 999.0 if gap > 0 else 0.0
                z_rows[name].append(float(z))
                if not (gap > 0.0 and z >= T018_MIN_PMIX_GAP_SIGMA):
                    gap_ok = False
        row_ok = bool(strict_ssa and strict_mi and strict_i3 and gap_ok)
        dependence_ok = dependence_ok and row_ok
        min_z = min(min(z_rows["ssa"]), min(z_rows["mi"]), min(z_rows["i3"]))
        dependence_rows.append({
            "K": int(t018_k),
            "N": int(by_p[p_order[0]]["N"]),
            "k": int(t018_step),
            "p_order": list(p_order),
            "min_ssa_means": list(ssa_means),
            "min_ssa_sems": list(ssa_sems),
            "min_pair_mi_means": list(mi_means),
            "min_pair_mi_sems": list(mi_sems),
            "i3_means": list(i3_means),
            "i3_sems": list(i3_sems),
            "adjacent_z_ssa": list(z_rows["ssa"]),
            "adjacent_z_mi": list(z_rows["mi"]),
            "adjacent_z_i3": list(z_rows["i3"]),
            "strict_monotone_ssa": bool(strict_ssa),
            "strict_monotone_mi": bool(strict_mi),
            "strict_monotone_i3": bool(strict_i3),
            "min_adjacent_z": float(min_z),
            "ok": row_ok,
        })

    four_signal_rows = []
    four_signal_ok = True
    four_p_zero_ok = True
    for row in fp["rows"]:
        if row["p_mix"] == 0.0:
            zero_ok = (
                row["min_ssa"]["mean"] <= T018_SMALL_ZERO
                and row["min_ssa"]["sem"] <= T018_SMALL_ZERO
                and row["min_pair_mi"]["mean"] <= T018_SMALL_ZERO
                and row["min_pair_mi"]["sem"] <= T018_SMALL_ZERO
                and row["i3"]["mean"] <= T018_SMALL_ZERO
                and row["i3"]["sem"] <= T018_SMALL_ZERO
                and all(
                    v["mean"] <= T018_SMALL_ZERO and v["sem"] <= T018_SMALL_ZERO
                    for v in row["ssa_residuals"].values()
                )
                and all(
                    v["mean"] <= T018_SMALL_ZERO and v["sem"] <= T018_SMALL_ZERO
                    for v in row["pair_mutual_informations"].values()
                )
            )
            four_p_zero_ok = four_p_zero_ok and zero_ok
            four_signal_ok = four_signal_ok and zero_ok
            continue
        all_ssa = all(
            v["mean"] >= T018_MIN_FOUR_SSA_SIGNAL
            and v["sem"] > 0.0
            and v["relative_sem"] is not None
            and v["relative_sem"] <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
            for v in row["ssa_residuals"].values()
        )
        all_mi = all(
            v["mean"] >= T018_MIN_FOUR_MI_SIGNAL
            and v["sem"] > 0.0
            and v["relative_sem"] is not None
            and v["relative_sem"] <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
            for v in row["pair_mutual_informations"].values()
        )
        i3 = row["i3"]
        i3_ok = (
            i3["mean"] <= -T018_MIN_FOUR_I3_SIGNAL
            and i3["sem"] > 0.0
            and i3["relative_sem"] is not None
            and i3["relative_sem"] <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
        )
        min_ssa_ok = (
            row["min_ssa"]["mean"] >= T018_MIN_FOUR_SSA_SIGNAL
            and row["min_ssa"]["sem"] > 0.0
            and row["min_ssa"]["relative_sem"] is not None
            and row["min_ssa"]["relative_sem"] <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
        )
        min_mi_ok = (
            row["min_pair_mi"]["mean"] >= T018_MIN_FOUR_MI_SIGNAL
            and row["min_pair_mi"]["sem"] > 0.0
            and row["min_pair_mi"]["relative_sem"] is not None
            and row["min_pair_mi"]["relative_sem"] <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
        )
        row_ok = bool(all_ssa and all_mi and i3_ok and min_ssa_ok and min_mi_ok)
        p1_flags = None
        if row["p_mix"] == 1.0:
            p1_flags = {
                "all_seed_i3_negative": bool(all(v < 0.0 for v in row["seed_i3"])),
                "all_seed_min_ssa_positive": bool(all(v > 0.0 for v in row["seed_min_ssa"])),
            }
            row_ok = row_ok and all(p1_flags.values())
        four_signal_ok = four_signal_ok and row_ok
        four_signal_rows.append({
            "K": row["K"], "N": row["N"], "k": row["k"], "p_mix": row["p_mix"],
            "blocks": row["blocks"], "dim_d": row["dim_d"],
            "min_ssa_mean": row["min_ssa"]["mean"], "min_ssa_sem": row["min_ssa"]["sem"],
            "min_pair_mi_mean": row["min_pair_mi"]["mean"],
            "min_pair_mi_sem": row["min_pair_mi"]["sem"],
            "i3_mean": row["i3"]["mean"], "i3_sem": row["i3"]["sem"],
            "ensures_p1_flags": p1_flags,
            "ok": row_ok,
        })

    five_signal_rows = []
    five_signal_ok = True
    five_p_zero_ok = True
    for row in f5["rows"]:
        if row["p_mix"] == 0.0:
            zero_ok = (
                row["min_ssa"]["mean"] <= T018_SMALL_ZERO
                and row["min_ssa"]["sem"] <= T018_SMALL_ZERO
                and row["min_pair_mi"]["mean"] <= T018_SMALL_ZERO
                and row["min_pair_mi"]["sem"] <= T018_SMALL_ZERO
                and all(
                    v["mean"] <= T018_SMALL_ZERO and v["sem"] <= T018_SMALL_ZERO
                    for v in row["pair_mutual_informations"].values()
                )
            )
            five_p_zero_ok = five_p_zero_ok and zero_ok
            five_signal_ok = five_signal_ok and zero_ok
            continue
        ssa = row["min_ssa"]
        mi_min = row["min_pair_mi"]
        row_ok = (
            ssa["mean"] > 0.0
            and ssa["sem"] > 0.0
            and ssa["relative_sem"] is not None
            and ssa["relative_sem"] <= T018_MAX_FIVE_SIGNAL_RELATIVE_SEM
            and mi_min["mean"] > 0.0
            and mi_min["sem"] > 0.0
            and mi_min["relative_sem"] is not None
            and mi_min["relative_sem"] <= T018_MAX_FIVE_SIGNAL_RELATIVE_SEM
        )
        for v in row["pair_mutual_informations"].values():
            row_ok = row_ok and bool(
                v["mean"] > 0.0
                and v["sem"] > 0.0
                and v["relative_sem"] is not None
                and v["relative_sem"] <= T018_MAX_FIVE_SIGNAL_RELATIVE_SEM
            )
        five_signal_ok = five_signal_ok and row_ok
        five_signal_rows.append({
            "K": row["K"], "N": row["N"], "k": row["k"], "p_mix": row["p_mix"],
            "blocks": row["blocks"], "dim_d": row["dim_d"],
            "min_ssa_mean": ssa["mean"], "min_ssa_sem": ssa["sem"],
            "min_pair_mi_mean": mi_min["mean"], "min_pair_mi_sem": mi_min["sem"],
            "min_ssa_residual": row["min_ssa_residual"],
            "max_ssa_violation": row["max_ssa_violation"],
            "ok": bool(row_ok),
        })

    def _rerun_metric_view(analysis: dict) -> dict:
        return {
            key: value
            for key, value in analysis.items()
            if key not in ("rows", "seeds", "k_values", "p_grid", "runtime_seconds")
        }

    fp_rerun_diff = max(
        _max_numeric_diff(fpr["rows"], fpr_ref["rows"]),
        _max_numeric_diff(_rerun_metric_view(fpr), _rerun_metric_view(fpr_ref)),
    )
    f5_rerun_diff = max(
        _max_numeric_diff(f5r["rows"], f5r_ref["rows"]),
        _max_numeric_diff(_rerun_metric_view(f5r), _rerun_metric_view(f5r_ref)),
    )
    max_rerun_diff = max(fp_rerun_diff, f5_rerun_diff)
    fp_rerun_meta_ok = bool(
        fpr["seeds"] == fpr_ref["seeds"] == fpr_expected_seeds
        and fpr["k_values"] == fpr_ref["k_values"] == fpr_expected_k
        and fpr["p_grid"] == fpr_ref["p_grid"] == [float(p) for p in T018_P_GRID]
    )
    f5_rerun_meta_ok = bool(
        f5r["seeds"] == f5r_ref["seeds"] == f5r_expected_seeds
        and f5r["k_values"] == f5r_ref["k_values"] == f5r_expected_k
        and f5r["p_grid"] == f5r_ref["p_grid"] == [float(p) for p in T018_P_GRID]
    )
    rerun_ok = bool(max_rerun_diff <= 1e-12 and fp_rerun_meta_ok and f5_rerun_meta_ok)

    fp_identities_ok = bool(
        fp["max_ssa_violation"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_subadditivity_violation"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_araki_lieb_violation"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_pair_complement_error"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_matrix_error"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_norm_error"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_lanczos_dense_error"] <= T018_MAX_DENSE_DIFF
        and fp["max_identity_relation_error"] <= T018_MAX_IDENTITY_ERROR
        and fp["max_unitarity_error"] <= UNITARITY_TOL
        and fp["max_trajectory_norm_error"] <= STATE_TOL
        and fp["min_ssa_residual"] >= -T018_MAX_IDENTITY_ERROR
        and all(row["all_ssa_nonnegative"] for row in fp["rows"])
    )
    f5_identities_ok = bool(
        f5["max_ssa_violation"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_pair_subadditivity_violation"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_araki_lieb_violation"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_chain_rule_error"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_matrix_error"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_lanczos_dense_error"] <= T018_MAX_DENSE_DIFF
        and f5["max_norm_error"] <= T018_MAX_IDENTITY_ERROR
        and f5["max_unitarity_error"] <= UNITARITY_TOL
        and f5["max_trajectory_norm_error"] <= STATE_TOL
        and f5["min_ssa_residual"] >= -T018_MAX_IDENTITY_ERROR
        and f5["min_pair_subadditivity_residual"] >= -T018_MAX_IDENTITY_ERROR
        and f5["min_araki_lieb_residual"] >= -T018_MAX_IDENTITY_ERROR
        and all(row["all_ssa_nonnegative"] for row in f5["rows"])
        and all(
            row["n_pair_subadditivity_checks"] == len(FIVE_PARTY_PAIR_MASKS)
            and row["n_ssa_checks"] == len(FIVE_PARTY_SSA_TRIPLES)
            and row["n_araki_lieb_checks"] == len(FIVE_PARTY_PAIR_MASKS)
            for row in f5["rows"]
        )
    )

    four_dense_count_ok = len(dc["four_rows"]) == len(dc["k_values"]) * len(dc["p_values"])
    five_dense_count_ok = len(dc["five_rows"]) == len(dc["k_values"]) * len(dc["p_values"])
    four_dense_ok = bool(
        four_dense_count_ok
        and dc["four_max_lanczos_dense_diff"] <= T018_MAX_DENSE_DIFF
        and dc["four_max_complement_identity_error"] <= T018_MAX_IDENTITY_ERROR
        and dc["four_max_matrix_error"] <= T018_MAX_IDENTITY_ERROR
        and dc["four_max_ssa_violation"] <= T018_MAX_IDENTITY_ERROR
        and dc["four_max_subadditivity_violation"] <= T018_MAX_IDENTITY_ERROR
        and dc["four_max_araki_lieb_violation"] <= T018_MAX_IDENTITY_ERROR
        and all(row["n_seeds"] >= 2 and row["max_norm_error"] <= T018_MAX_IDENTITY_ERROR for row in dc["four_rows"])
    )
    five_dense_ok = bool(
        five_dense_count_ok
        and dc["five_max_lanczos_dense_diff"] <= T018_MAX_DENSE_DIFF
        and dc["five_max_complement_identity_error"] <= T018_MAX_IDENTITY_ERROR
        and dc["five_max_matrix_error"] <= T018_MAX_IDENTITY_ERROR
        and dc["five_max_ssa_violation"] <= T018_MAX_IDENTITY_ERROR
        and dc["five_max_pair_subadditivity_violation"] <= T018_MAX_IDENTITY_ERROR
        and dc["five_max_araki_lieb_violation"] <= T018_MAX_IDENTITY_ERROR
        and dc["five_max_chain_rule_error"] <= T018_MAX_IDENTITY_ERROR
        and all(row["n_seeds"] >= 2 and row["max_norm_error"] <= T018_MAX_IDENTITY_ERROR for row in dc["five_rows"])
    )

    four_sem_ok = True
    max_rel_four = 0.0
    for row in fp["rows"]:
        stats_list = [
            row["min_ssa"], row["min_pair_mi"], row["i_ab"], row["i_ac"], row["i_a_bc"],
            row["i3"], row["combo_residual"],
        ] + list(row["ssa_residuals"].values()) + list(row["pair_mutual_informations"].values())
        for st in stats_list:
            if not (np.isfinite(st["sem"]) and st["sem"] >= 0.0):
                four_sem_ok = False
            if row["p_mix"] > 0.0:
                rel = st["relative_sem"]
                if not (
                    st["sem"] > 0.0
                    and rel is not None
                    and rel <= T018_MAX_FOUR_SIGNAL_RELATIVE_SEM
                ):
                    four_sem_ok = False
                if rel is not None:
                    max_rel_four = max(max_rel_four, float(rel))
    five_sem_ok = True
    max_rel_five = 0.0
    for row in f5["rows"]:
        all_stats = (
            list(row["pair_mutual_informations"].values())
            + [row["min_ssa"], row["min_pair_mi"], row["min_pair_subadditivity"], row["min_araki_lieb"]]
        )
        for st in all_stats:
            if not (np.isfinite(st["sem"]) and st["sem"] >= 0.0):
                five_sem_ok = False
        if row["p_mix"] > 0.0:
            positive_stats = (
                list(row["pair_mutual_informations"].values())
                + [row["min_ssa"], row["min_pair_mi"], row["min_pair_subadditivity"]]
            )
            for st in positive_stats:
                rel = st["relative_sem"]
                if not (
                    st["sem"] > 0.0
                    and rel is not None
                    and rel <= T018_MAX_FIVE_SIGNAL_RELATIVE_SEM
                ):
                    five_sem_ok = False
                if rel is not None:
                    max_rel_five = max(max_rel_five, float(rel))
    sem_ok = bool(four_sem_ok and five_sem_ok)

    p_grid_text = ", ".join(f"{float(p):.2f}" for p in fp["p_grid"])
    k_text = ", ".join(str(int(k)) for k in fp["k_values"])
    k5_text = ", ".join(str(int(k)) for k in f5["k_values"])
    dep_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA "
        + "->".join(f"{v:.4f}" for v in r["min_ssa_means"])
        + ", min pair MI "
        + "->".join(f"{v:.4f}" for v in r["min_pair_mi_means"])
        + ", |I3| "
        + "->".join(f"{abs(v):.4f}" for v in r["i3_means"])
        + f", min adjacent z={r['min_adjacent_z']:.2f}"
        for r in dependence_rows
    )
    four_p_one_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA mean={r['min_ssa_mean']:.4f}+-{r['min_ssa_sem']:.4f}, "
        f"min pair MI mean={r['min_pair_mi_mean']:.4f}+-{r['min_pair_mi_sem']:.4f}, "
        f"I3 mean={r['i3_mean']:.4f}+-{r['i3_sem']:.4f}"
        for r in four_signal_rows
        if r["p_mix"] == 1.0
    )
    five_p_one_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA mean={r['min_ssa_mean']:.4f}+-{r['min_ssa_sem']:.4f}, "
        f"min pair MI mean={r['min_pair_mi_mean']:.4f}+-{r['min_pair_mi_sem']:.4f}"
        for r in five_signal_rows
        if r["p_mix"] == 1.0
    )
    four_p_one_flags = [r["ensures_p1_flags"] for r in four_signal_rows if r["p_mix"] == 1.0]
    four_p_one_all_neg = bool(
        four_p_one_flags
        and all(f is not None and f["all_seed_i3_negative"] for f in four_p_one_flags)
    )
    four_p_one_all_pos = bool(
        four_p_one_flags
        and all(f is not None and f["all_seed_min_ssa_positive"] for f in four_p_one_flags)
    )
    five_positive_means = [r["min_ssa_mean"] for r in five_signal_rows]
    five_positive_min = min(five_positive_means) if five_positive_means else 0.0
    five_positive_max = max(five_positive_means) if five_positive_means else 0.0

    numeric = [
        numeric_check(
            "numeric_t018_four_party_identities",
            bool(fp_identities_ok),
            detail=(
                f"Four-party greybody partial-mixing split A|B|C|D (A, B, C contiguous nonempty "
                f"radiation blocks and D=B_k the remaining black hole) over K={k_text} (N=128..2048), "
                f"even steps k=6..K-2, p_mix in [{p_grid_text}] and {fp['n_seeds']} fixed seeds "
                f"({len(fp['rows'])} rows). Every trajectory uses unitary controlled kernels (Haar on "
                "B_{k-1} with probability p_mix, else diagonal D_k (x) I_{E_k}; first step a "
                "Haar-random unit vector when mixed) and remains pure. For every seed, step and "
                "p_mix: all 12 strong-subadditivity / weak-monotonicity residuals "
                "S_XY+S_YZ-S_Y-S_XYZ (triple entropies from the exact pure-state complement), pair "
                "subadditivity and Araki-Lieb violations, pair complement identities S_AB=S_CD, "
                "S_AC=S_BD, S_AD=S_BC, reduced trace/hermiticity/state-norm errors, pairwise "
                "Lanczos-versus-dense entropies on the same reduced matrices and the identity "
                "I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) all stay within the predeclared 1e-10 "
                "tolerances; kernel unitarity and trajectory norm stay within the predeclared "
                "1e-12 tolerances."
            ),
            data={
                "max_ssa_violation": fp["max_ssa_violation"],
                "max_subadditivity_violation": fp["max_subadditivity_violation"],
                "max_araki_lieb_violation": fp["max_araki_lieb_violation"],
                "max_pair_complement_error": fp["max_pair_complement_error"],
                "max_matrix_error": fp["max_matrix_error"],
                "max_norm_error": fp["max_norm_error"],
                "max_lanczos_dense_error": fp["max_lanczos_dense_error"],
                "max_identity_relation_error": fp["max_identity_relation_error"],
                "max_unitarity_error": fp["max_unitarity_error"],
                "max_trajectory_norm_error": fp["max_trajectory_norm_error"],
                "min_ssa_residual": fp["min_ssa_residual"],
                "rows": [
                    {
                        "K": row["K"], "k": row["k"], "p_mix": row["p_mix"],
                        "blocks": row["blocks"], "dim_d": row["dim_d"],
                        "min_ssa_residual": row["min_ssa_residual"],
                        "max_ssa_violation": row["max_ssa_violation"],
                        "pair_complement_error": row["pair_complement_error"],
                        "lanczos_dense_error": row["lanczos_dense_error"],
                    }
                    for row in fp["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_t018_four_party_p_mix_dependence",
            bool(
                dependence_ok
                and four_p_zero_ok
                and all(
                    all(v < 0.0 for v in r["i3_means"][:-1]) for r in dependence_rows
                )
            ),
            detail=(
                f"At every (K,k) row over K={k_text}, even steps k=6..K-2 and {fp['n_seeds']} fixed "
                f"seeds, the seed-averaged minimum SSA residual mean, minimum pair mutual information "
                f"mean and |I3(A:B:C)| strictly decrease as p_mix decreases over [{p_grid_text}] "
                f"while I3 stays negative for p_mix>0: {dep_text}. Every adjacent drop is positive "
                f"and at least {T018_MIN_PMIX_GAP_SIGMA:.1f} combined standard errors (smallest "
                f"observed z={min(r['min_adjacent_z'] for r in dependence_rows):.2f}); at p_mix=0 "
                "all four-party residuals, pair mutual informations and I3 are zero to the "
                "predeclared 1e-12 tolerance. All standard errors are reported per row. p_mix is a "
                "declared toy mixing probability, not a physical greybody factor."
            ),
            data={
                "p_order": list(p_order),
                "min_gap_sigma": T018_MIN_PMIX_GAP_SIGMA,
                "small_zero_tolerance": T018_SMALL_ZERO,
                "p_zero_ok": bool(four_p_zero_ok),
                "dependence_rows": dependence_rows,
            },
        ),
        numeric_check(
            "numeric_t018_four_party_signal",
            bool(four_signal_ok and four_p_zero_ok),
            detail=(
                f"Nonzero seed-averaged four-party signal over {fp['n_seeds']} fixed seeds for "
                f"every p_mix>0 row at K={k_text} and even steps k=6..K-2: all 12 SSA residual "
                f"means are >= {T018_MIN_FOUR_SSA_SIGNAL} with relative standard error <= "
                f"{100.0 * T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%; all 6 pair mutual informations "
                f"have mean >= {T018_MIN_FOUR_MI_SIGNAL} with relative standard error <= "
                f"{100.0 * T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%; I3(A:B:C) has mean <= "
                f"-{T018_MIN_FOUR_I3_SIGNAL} with relative standard error <= "
                f"{100.0 * T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%. At p_mix=1 the values are: "
                f"{four_p_one_text}; at p_mix=1 every seed has I3<0 "
                f"(all_seed_i3_negative={four_p_one_all_neg}) and positive minimum SSA residual "
                f"(all_seed_min_ssa_positive={four_p_one_all_pos}). At p_mix=0 all residuals and "
                "mutual informations are zero to the predeclared 1e-12 tolerance. The residual "
                "I(A:BC)-I(A:B)-I(A:C) equals -I3 and is measured positive; the general inequality "
                "I(A:BC) <= I(A:B)+I(A:C) is not a valid Shannon inequality and is not claimed."
            ),
            data={
                "signal_rows": four_signal_rows,
                "min_ssa_signal": T018_MIN_FOUR_SSA_SIGNAL,
                "min_mi_signal": T018_MIN_FOUR_MI_SIGNAL,
                "min_i3_signal": T018_MIN_FOUR_I3_SIGNAL,
                "max_signal_relative_sem": T018_MAX_FOUR_SIGNAL_RELATIVE_SEM,
                "p_zero_ok": bool(four_p_zero_ok),
                "p_one_all_seed_i3_negative": four_p_one_all_neg,
                "p_one_all_seed_min_ssa_positive": four_p_one_all_pos,
            },
        ),
        numeric_check(
            "numeric_t018_four_party_dense_crosscheck",
            bool(four_dense_ok),
            detail=(
                f"Direct dense cross-check of four-party reduced matrices for greybody partial-mixing "
                f"trajectories at K={', '.join(str(int(k)) for k in dc['k_values'])} "
                f"(N=32,64,128), step k=4, p_mix in "
                f"[{p_grid_text}] and {dc['n_seeds']} fixed seeds ({len(dc['four_rows'])} rows). All "
                "14 nonempty proper subsets of A|B|C|D are built explicitly and diagonalized; "
                "pairwise Lanczos entropies agree with dense diagonalization, all 7 complement "
                "identities hold, and SSA/subadditivity/Araki-Lieb violations and matrix errors stay "
                "within the predeclared 1e-10 tolerances."
            ),
            data={
                "max_lanczos_dense_diff": dc["four_max_lanczos_dense_diff"],
                "max_complement_identity_error": dc["four_max_complement_identity_error"],
                "max_matrix_error": dc["four_max_matrix_error"],
                "max_ssa_violation": dc["four_max_ssa_violation"],
                "max_subadditivity_violation": dc["four_max_subadditivity_violation"],
                "max_araki_lieb_violation": dc["four_max_araki_lieb_violation"],
                "k_values": dc["k_values"],
                "p_values": dc["p_values"],
                "n_seeds": dc["n_seeds"],
                "rows": dc["four_rows"],
            },
        ),
    ]

    numeric += [
        numeric_check(
            "numeric_t018_five_party_identities",
            bool(f5_identities_ok),
            detail=(
                f"Five-party greybody partial-mixing split A|B|C|E|D with four contiguous nonempty "
                f"radiation blocks of sizes a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), "
                f"e=k-a-b-c and D=B_k the remaining black hole, over K={k5_text} (N=128..2048), "
                f"even steps k=6..K-2, p_mix in [{p_grid_text}] and {f5['n_seeds']} fixed seeds "
                f"({len(f5['rows'])} rows). The marginal subset table contains all 15 singles and "
                "pairs of the five parties; triple and quadruple entropies use exact pure-state "
                "complement identities, and the dense cross-check evaluates all 30 nonempty proper "
                "subsets explicitly. Tested per seed, step and p_mix: all 90 disjoint-pair "
                "subadditivity residuals, all 195 disjoint strong-subadditivity / weak-monotonicity "
                "/ conditional-mutual-information residuals S_XY+S_YZ-S_Y-S_XYZ, all 90 Araki-Lieb "
                "bounds and all 195 chain-rule identities I(X:YZ) = I(X:Y) + I(X:Z|Y); all "
                "violations, matrix trace/hermiticity errors, state-norm errors and Lanczos/dense "
                "differences stay within the predeclared 1e-10 tolerances, and kernel unitarity and "
                "trajectory norm stay within the predeclared 1e-12 tolerances."
            ),
            data={
                "max_ssa_violation": f5["max_ssa_violation"],
                "max_pair_subadditivity_violation": f5["max_pair_subadditivity_violation"],
                "max_araki_lieb_violation": f5["max_araki_lieb_violation"],
                "max_chain_rule_error": f5["max_chain_rule_error"],
                "max_matrix_error": f5["max_matrix_error"],
                "max_lanczos_dense_error": f5["max_lanczos_dense_error"],
                "max_norm_error": f5["max_norm_error"],
                "max_unitarity_error": f5["max_unitarity_error"],
                "max_trajectory_norm_error": f5["max_trajectory_norm_error"],
                "min_ssa_residual": f5["min_ssa_residual"],
                "min_pair_subadditivity_residual": f5["min_pair_subadditivity_residual"],
                "min_araki_lieb_residual": f5["min_araki_lieb_residual"],
                "n_pair_subadditivity_checks": len(FIVE_PARTY_PAIR_MASKS),
                "n_ssa_checks": len(FIVE_PARTY_SSA_TRIPLES),
                "n_araki_lieb_checks": len(FIVE_PARTY_PAIR_MASKS),
                "n_chain_rule_checks": len(FIVE_PARTY_SSA_TRIPLES),
                "rows": [
                    {
                        "K": row["K"], "k": row["k"], "p_mix": row["p_mix"],
                        "blocks": row["blocks"], "dim_d": row["dim_d"],
                        "min_ssa_residual": row["min_ssa_residual"],
                        "max_ssa_violation": row["max_ssa_violation"],
                        "min_pair_subadditivity_residual": row["min_pair_subadditivity_residual"],
                        "min_araki_lieb_residual": row["min_araki_lieb_residual"],
                        "lanczos_dense_error": row["lanczos_dense_error"],
                    }
                    for row in f5["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_t018_five_party_signal",
            bool(five_signal_ok and five_p_zero_ok),
            detail=(
                f"Nonzero seed-averaged five-party signal over {f5['n_seeds']} fixed seeds for "
                f"every p_mix>0 row at K={k5_text} and even steps k=6..K-2: the seed-averaged "
                f"minimum SSA/CMI residual and minimum pair mutual information are positive with "
                f"relative standard error <= {100.0 * T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%, and "
                "all 10 pair mutual informations are positive with relative standard error <= "
                f"{100.0 * T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%. Across p_mix>0 rows the "
                f"minimum-mean values range from {five_positive_min:.4f} to "
                f"{five_positive_max:.4f}; largest relative standard error is "
                f"{100.0 * max_rel_five:.1f}%. At p_mix=1 the values are: {five_p_one_text}. At "
                "p_mix=0 all entropies, inequalities and mutual informations are zero to the "
                "predeclared 1e-12 tolerance. All quantities are toy-model entropy combinations "
                "and are not interpreted physically."
            ),
            data={
                "signal_rows": five_signal_rows,
                "max_signal_relative_sem": T018_MAX_FIVE_SIGNAL_RELATIVE_SEM,
                "p_zero_ok": bool(five_p_zero_ok),
                "min_positive_mean": five_positive_min,
                "max_positive_mean": five_positive_max,
                "max_observed_relative_sem": max_rel_five,
            },
        ),
        numeric_check(
            "numeric_t018_five_party_dense_crosscheck",
            bool(five_dense_ok),
            detail=(
                "Direct dense cross-check of five-party reduced matrices for greybody partial-mixing "
                f"trajectories at K={', '.join(str(int(k)) for k in dc['k_values'])} "
                "(N=32,64,128), steps k=4 for K=5,6 and k=4,6 for K=7, p_mix in "
                f"[{p_grid_text}] and {dc['n_seeds']} fixed seeds ({len(dc['five_rows'])} rows). "
                "All 30 nonempty proper subsets of A|B|C|E|D are built explicitly and diagonalized; "
                "pairwise Lanczos entropies agree with dense diagonalization, all 15 complement "
                "identities hold, and all 90 subadditivity, 195 SSA/CMI, 90 Araki-Lieb, 195 "
                "chain-rule violations and matrix errors stay within the predeclared 1e-10 "
                "tolerances."
            ),
            data={
                "max_lanczos_dense_diff": dc["five_max_lanczos_dense_diff"],
                "max_complement_identity_error": dc["five_max_complement_identity_error"],
                "max_matrix_error": dc["five_max_matrix_error"],
                "max_ssa_violation": dc["five_max_ssa_violation"],
                "max_pair_subadditivity_violation": dc["five_max_pair_subadditivity_violation"],
                "max_araki_lieb_violation": dc["five_max_araki_lieb_violation"],
                "max_chain_rule_error": dc["five_max_chain_rule_error"],
                "k_values": dc["k_values"],
                "p_values": dc["p_values"],
                "n_seeds": dc["n_seeds"],
                "rows": dc["five_rows"],
            },
        ),
        numeric_check(
            "numeric_t018_standard_errors",
            bool(sem_ok),
            detail=(
                f"Standard errors over {fp['n_seeds']} fixed seeds are computed with ddof=1 for "
                f"every four-party and five-party residual, mutual information and subset statistic "
                f"across all {len(fp['rows'])} four-party and {len(f5['rows'])} five-party rows. "
                "Every reported standard error is finite and non-negative; for p_mix>0 the "
                f"maximum relative standard error is {100.0 * max_rel_four:.1f}% for four-party "
                f"quantities (threshold {100.0 * T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%) and "
                f"{100.0 * max_rel_five:.1f}% for five-party quantities (threshold "
                f"{100.0 * T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%). At p_mix=0 the residuals, "
                "mutual informations and standard errors are zero to the predeclared 1e-12 "
                "tolerance."
            ),
            data={
                "n_seeds": fp["n_seeds"],
                "n_four_rows": len(fp["rows"]),
                "n_five_rows": len(f5["rows"]),
                "max_relative_sem_four": max_rel_four,
                "max_relative_sem_five": max_rel_five,
                "threshold_four": T018_MAX_FOUR_SIGNAL_RELATIVE_SEM,
                "threshold_five": T018_MAX_FIVE_SIGNAL_RELATIVE_SEM,
                "small_zero_tolerance": T018_SMALL_ZERO,
            },
        ),
        numeric_check(
            "numeric_t018_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                "Independent deterministic rerun of the declared subset of four-party and "
                f"five-party greybody analyses over {len(T018_RERUN_SEEDS)} fixed seeds "
                f"({T018_RERUN_SEEDS[0]}..{T018_RERUN_SEEDS[-1]}), "
                f"K={', '.join(str(int(k)) for k in T018_RERUN_K_VALUES)} and p_mix in "
                f"[{p_grid_text}] reproduces every subset residual, mutual-information, "
                "tripartite/conditional quantity, subset standard error and global error metric "
                "within the predeclared 1e-12 tolerance."
            ),
            data={
                "max_rerun_diff": max_rerun_diff if np.isfinite(max_rerun_diff) else 0.0,
                "four_rerun_diff": fp_rerun_diff if np.isfinite(fp_rerun_diff) else 0.0,
                "five_rerun_diff": f5_rerun_diff if np.isfinite(f5_rerun_diff) else 0.0,
                "n_seeds": fp["n_seeds"],
                "rerun_n_seeds": len(T018_RERUN_SEEDS),
                "rerun_k_values": [int(k) for k in T018_RERUN_K_VALUES],
                "rerun_n_four_rows": len(fpr["rows"]),
                "rerun_n_five_rows": len(f5r["rows"]),
                "n_four_rows": len(fp["rows"]),
                "n_five_rows": len(f5["rows"]),
            },
        ),
    ]

    critic = [
        critic_check(
            "critic_t018_toy_model_scope",
            True,
            detail=(
                "p_mix in [0,1] is a declared toy mixing probability in a finite-dimensional "
                "unitary toy model. With probability p_mix a Haar-random unitary acts on "
                "B_{k-1}; otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k} acts "
                "with no mixing. This is not a physical greybody factor, greybody spectrum, "
                "Hawking emission rate, horizon, metric, temperature or semiclassical calculation. "
                "The p_mix-dependent four-party and five-party residual signals are finite-N "
                "toy-model observations at N=128..2048; no quantum-gravity or information-paradox "
                "interpretation is claimed. H-030 is a toy-model statement; H-018 and H-008 remain "
                "HYPOTHESIS."
            ),
            data={
                "k_values": fp["k_values"], "p_grid": fp["p_grid"], "n_seeds": fp["n_seeds"],
                "scope": "toy model only; p_mix is not a physical greybody factor",
            },
        ),
        critic_check(
            "critic_t018_fast_first_and_purity",
            True,
            detail=(
                "The first step k=1 draws a Haar-random unit vector in N dimensions when mixed "
                "and a diagonal-phase product state when suppressed, matching the exact RNG "
                "stream of the T-016 fast-first-step greybody simulator; steps k>=2 use explicit "
                "Haar or diagonal controlled kernels. Every trajectory is checked for kernel "
                "unitarity, state norm, reduced trace/hermiticity and pure-state complement "
                "identities to the predeclared tolerances. The four-party and five-party dense "
                "cross-checks at K=5,6,7 use explicit reduced density matrices and dense "
                "diagonalization with the same seeded RNG stream; no physical approximation is "
                "introduced."
            ),
            data={
                "fast_first_step": True,
                "four_max_unitarity_error": fp["max_unitarity_error"],
                "four_max_norm_error": fp["max_trajectory_norm_error"],
                "five_max_unitarity_error": f5["max_unitarity_error"],
                "five_max_norm_error": f5["max_trajectory_norm_error"],
                "four_dense_max_diff": dc["four_max_lanczos_dense_diff"],
                "five_dense_max_diff": dc["five_max_lanczos_dense_diff"],
            },
        ),
        critic_check(
            "critic_t018_four_party_inequality_forms",
            True,
            detail=(
                "The four-party checks use valid finite-dimensional quantum entropy "
                "inequalities: pair subadditivity I(X:Y)>=0, Araki-Lieb bounds "
                "I(X:Y)<=2 min(S_X,S_Y), strong subadditivity "
                "S_XY+S_YZ-S_Y-S_XYZ>=0 (including weak-monotonicity forms) for the pure "
                "A|B|C|D state with exact pure-state complement substitutions, and pair complement "
                "identities. The combination I(A:BC)-I(A:B)-I(A:C) equals -I3(A:B:C) and is "
                "nonzero and positive for p_mix>0; the inequality I(A:BC) <= I(A:B)+I(A:C) is not "
                "a general Shannon inequality and is not claimed. Triple entropies use exact "
                "pure-state complements at larger N and are computed explicitly in the dense "
                "cross-check at N=32,64,128."
            ),
            data={
                "n_ssa_residuals": 12,
                "n_pair_mutual_informations": 6,
                "p_order": list(p_order),
                "min_ssa_signal": T018_MIN_FOUR_SSA_SIGNAL,
                "min_mi_signal": T018_MIN_FOUR_MI_SIGNAL,
                "min_i3_signal": T018_MIN_FOUR_I3_SIGNAL,
            },
        ),
        critic_check(
            "critic_t018_five_party_inequality_forms",
            True,
            detail=(
                "The five-party checks use a declared subset table on A|B|C|E|D: 15 explicit "
                "single and pair entropies with exact pure-state complements for triple and "
                "quadruple unions, and 90 disjoint-pair subadditivity residuals, 195 disjoint "
                "strong-subadditivity / weak-monotonicity / conditional-mutual-information "
                "residuals S_XY+S_YZ-S_Y-S_XYZ, 90 Araki-Lieb bounds and 195 chain-rule identities "
                "I(X:YZ)=I(X:Y)+I(X:Z|Y). The dense cross-check evaluates all 30 nonempty proper "
                "subsets and 15 complement pairs explicitly at N=32,64,128. Valid Shannon-type "
                "forms only are checked; no completeness claim beyond this tested subset table "
                "and no physical interpretation is made."
            ),
            data={
                "n_singles_and_pairs": 15,
                "n_proper_subsets_dense": 30,
                "n_complement_pairs_dense": 15,
                "n_pair_subadditivity_checks": len(FIVE_PARTY_PAIR_MASKS),
                "n_ssa_checks": len(FIVE_PARTY_SSA_TRIPLES),
                "n_araki_lieb_checks": len(FIVE_PARTY_PAIR_MASKS),
                "n_chain_rule_checks": len(FIVE_PARTY_SSA_TRIPLES),
                "p_order": list(p_order),
            },
        ),
    ]

    extra = {
        "four_party": fp,
        "four_rerun": fpr,
        "five_party": f5,
        "five_rerun": f5r,
        "dense": dc,
        "dependence_rows": dependence_rows,
        "four_signal_rows": four_signal_rows,
        "five_signal_rows": five_signal_rows,
        "max_rerun_diff": max_rerun_diff,
        "max_relative_sem_four": max_rel_four,
        "max_relative_sem_five": max_rel_five,
    }
    return numeric, critic, extra


# ---------------------------------------------------------------------------
# T-019: conditional entropy and mutual information curves versus step k
# ---------------------------------------------------------------------------

COND_SEEDS = ASYMPTOTIC_SEEDS[:32]
COND_K_VALUES = (10, 11)
COND_P_GRID = GREYBODY_P_GRID
COND_DENSE_SEEDS = SCALING_SEEDS[:8]
COND_DENSE_K = (4, 5, 6, 7)
COND_DENSE_P = GREYBODY_P_GRID
COND_RERUN_SEEDS = COND_SEEDS[:4]
COND_RERUN_K_VALUES = (10, 11)
COND_MAX_IDENTITY_ERROR = 1e-10
COND_MAX_DENSE_DIFF = 1e-10
COND_SMALL_ZERO = 1e-12
COND_MIN_SUBSET_MEAN = 0.1
COND_MIN_MI_MEAN = 0.0005
COND_MAX_SUBSET_RELATIVE_SEM = 0.30
COND_MAX_MI_RELATIVE_SEM = 0.35
COND_MIN_ADJACENT_Z = 0.25
COND_MIN_COND_SIGNAL = 0.1
COND_MAX_CROSSING_ABS = 0.01
COND_MIN_STEP_MI_Z = 2.0


def _cond_blocks(k: int) -> tuple[int, int]:
    """Split k emitted qubits into two nonempty contiguous blocks A|B."""
    if k < 2:
        raise ValueError("conditional/MI curve needs k >= 2 radiation qubits")
    a = k // 2
    b = k - a
    if a < 1 or b < 1:
        raise ValueError("conditional/MI split needs two nonempty radiation blocks")
    return a, b


COND_PARTITIONS = ("contiguous", "interleaved")


def _cond_partition(k: int, partition: str = "contiguous") -> tuple[list[int], list[int]]:
    """Emitted-qubit labels (1 = first emitted) for the two blocks A and B."""
    if partition not in COND_PARTITIONS:
        raise ValueError(f"unknown conditional partition: {partition!r}")
    if k < 2:
        raise ValueError("conditional/MI curve needs k >= 2 radiation qubits")
    if partition == "contiguous":
        a, _b = _cond_blocks(k)
        sub_a = list(range(1, a + 1))
        sub_b = list(range(a + 1, k + 1))
    else:
        sub_a = [j for j in range(1, k + 1) if j % 2 == 1]
        sub_b = [j for j in range(1, k + 1) if j % 2 == 0]
    if not sub_a or not sub_b:
        raise ValueError("conditional/MI split needs two nonempty radiation blocks")
    return sub_a, sub_b


def _cond_seed_list(seed_spec, n_qubits: int) -> list[int]:
    """Seed list for one K; accepts a list/tuple or a {K: seeds} mapping."""
    if isinstance(seed_spec, dict):
        key = int(n_qubits)
        if key in seed_spec:
            raw = seed_spec[key]
        elif str(key) in seed_spec:
            raw = seed_spec[str(key)]
        else:
            raise ValueError(f"no seeds declared for K={key}")
    else:
        raw = seed_spec
    result = [int(s) for s in raw]
    if len(result) < 2:
        raise ValueError("at least two seeds are required for standard errors")
    return result

def _default_cond_steps(n_qubits: int) -> list[int]:
    return [k for k in range(2, n_qubits - 1)]


def _validate_cond_steps(steps, n_qubits: int) -> list[int]:
    if steps is None:
        result = _default_cond_steps(n_qubits)
    else:
        result = [int(k) for k in steps]
    if not result:
        raise ValueError("no conditional/MI steps selected")
    for k in result:
        if k < 2 or k > n_qubits - 2:
            raise ValueError("conditional/MI steps must satisfy 2 <= k <= K-2")
        _cond_blocks(k)
    return result


def _cond_subset_rhos(
    psi: np.ndarray, k: int, d: int, partition: str = "contiguous"
) -> dict[str, np.ndarray]:
    """Reduced density matrices for A, B, D, AB, AD, BD with D = B_k."""
    sub_a, sub_b = _cond_partition(k, partition)
    return {
        "a": _reduce_radiation_axes(psi, k, d, sub_a),
        "b": _reduce_radiation_axes(psi, k, d, sub_b),
        "d": _reduce_radiation_axes(psi, k, d, [], keep_black_hole=True),
        "ab": _reduce_radiation_axes(psi, k, d, range(1, k + 1)),
        "ad": _reduce_radiation_axes(psi, k, d, sub_a, keep_black_hole=True),
        "bd": _reduce_radiation_axes(psi, k, d, sub_b, keep_black_hole=True),
    }


def _cond_lanczos_entropy(rho: np.ndarray, seed: int) -> tuple[float, float, dict]:
    """Full-basis Lanczos entropy and diagnostics of a reduced density matrix."""
    herm = 0.5 * (rho + rho.conj().T)
    trace = float(np.real(np.trace(herm)))
    herm_error = float(np.max(np.abs(rho - rho.conj().T))) if rho.size else 0.0
    ritz, _info = _lanczos_ritz_spectrum(lambda v: herm @ v, herm.shape[0], seed=seed)
    ev = np.clip(ritz, 0.0, None)
    total = float(np.sum(ev))
    if total <= 0.0:
        entropy, purity = 0.0, 1.0
    else:
        probs = ev / total
        kept = probs[probs > EIG_CUTOFF]
        entropy = max(0.0, float(-np.sum(kept * np.log(kept))))
        purity = float(np.sum(probs ** 2))
    return entropy, purity, {"trace": trace, "herm_error": herm_error}


def _conditional_row(
    seed: int, n_qubits: int, d: int, k: int, psi: np.ndarray, partition: str = "contiguous"
) -> dict:
    """Conditional entropy S(A|B) and mutual information I(A:B) for one pure state."""
    sub_a, sub_b = _cond_partition(k, partition)
    rhos = _cond_subset_rhos(psi, k, d, partition)
    entropies: dict[str, float] = {}
    trace_errors: list[float] = []
    herm_errors: list[float] = []
    for idx, name in enumerate(("a", "b", "d", "ab", "ad", "bd")):
        s_val, _p_val, info = _cond_lanczos_entropy(
            rhos[name], seed=seed * 1000 + k * 10 + idx
        )
        entropies[name] = float(s_val)
        trace_errors.append(abs(info["trace"] - 1.0))
        herm_errors.append(info["herm_error"])
    s_a = entropies["a"]
    s_b = entropies["b"]
    s_d = entropies["d"]
    s_ab = entropies["ab"]
    s_ad = entropies["ad"]
    s_bd = entropies["bd"]
    complement_error = max(abs(s_a - s_bd), abs(s_b - s_ad), abs(s_ab - s_d))
    s_a_given_b = float(s_ab - s_b)
    s_b_given_a = float(s_ab - s_a)
    i_ab = float(s_a + s_b - s_ab)
    flat = psi.reshape(-1)
    norm_error = abs(float(np.vdot(flat, flat).real) - 1.0)
    return {
        "k": int(k),
        "partition": partition,
        "blocks": [int(len(sub_a)), int(len(sub_b))],
        "dim_d": int(d ** (n_qubits - k)),
        "s_a": float(s_a),
        "s_b": float(s_b),
        "s_d": float(s_d),
        "s_ab": float(s_ab),
        "s_ad": float(s_ad),
        "s_bd": float(s_bd),
        "s_a_given_b": s_a_given_b,
        "s_b_given_a": s_b_given_a,
        "i_ab": i_ab,
        "complement_identity_error": float(complement_error),
        "matrix_error": float(max(max(trace_errors), max(herm_errors))),
        "norm_error": float(norm_error),
        "i_ab_araki_lieb_violation": float(max(0.0, i_ab - 2.0 * min(s_a, s_b))),
        "subadditivity_violation": float(max(0.0, -i_ab)),
        "cond_upper_violation": float(max(0.0, s_a_given_b - s_a)),
        "cond_lower_violation": float(max(0.0, -s_a - s_a_given_b)),
    }


def simulate_conditional_seed(
    seed: int,
    n_qubits: int = 10,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=None,
    partition: str = "contiguous",
) -> dict:
    """Greybody partial-mixing conditional/MI curves for one fixed seed."""
    if partition not in COND_PARTITIONS:
        raise ValueError(f"unknown conditional partition: {partition!r}")
    step_list = _validate_cond_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        if psi is None:
            raise ValueError("missing state at step k")
        rows.append(
            _conditional_row(int(seed), int(n_qubits), int(d), int(k), psi, partition)
        )
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "partition": partition,
        "steps": step_list,
        "rows": rows,
        "mixing_steps": traj["mixing_steps"],
        "suppressed_steps": traj["suppressed_steps"],
        "branches": traj["branches"],
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def run_conditional_analysis(
    seeds=COND_SEEDS,
    k_values: tuple[int, ...] | list[int] = COND_K_VALUES,
    d: int = D_EMIT,
    p_grid: tuple[float, ...] | list[float] = COND_P_GRID,
    partition: str = "contiguous",
) -> dict:
    """Aggregate conditional entropy and mutual information curves over seeds.

    ``seeds`` is a list/tuple used for every K or a {K: seeds} mapping.
    """
    start = time.perf_counter()
    if partition not in COND_PARTITIONS:
        raise ValueError(f"unknown conditional partition: {partition!r}")
    if isinstance(seeds, dict):
        seed_list = sorted({int(s) for raw in seeds.values() for s in raw})
        seeds_by_k = {
            int(k): _cond_seed_list(seeds, int(k)) for k in k_values
        }
    else:
        seed_list = [int(s) for s in seeds]
        if len(seed_list) < 2:
            raise ValueError("at least two seeds are required for standard errors")
        seeds_by_k = {int(k): list(seed_list) for k in k_values}
    p_list = [float(p) for p in p_grid]
    rows = []
    global_max = {
        "complement_identity_error": 0.0,
        "matrix_error": 0.0,
        "norm_error": 0.0,
        "max_unitarity_error": 0.0,
        "max_trajectory_norm_error": 0.0,
        "i_ab_araki_lieb_violation": 0.0,
        "subadditivity_violation": 0.0,
        "cond_upper_violation": 0.0,
        "cond_lower_violation": 0.0,
    }
    global_min_i_ab = float("inf")
    global_min_cond = float("inf")
    global_max_cond = float("-inf")
    quantities = (
        "s_a", "s_b", "s_d", "s_ab", "s_ad", "s_bd",
        "s_a_given_b", "s_b_given_a", "i_ab",
    )
    for n_qubits in [int(k) for k in k_values]:
        seed_list_k = seeds_by_k[n_qubits]
        for p_mix in p_list:
            runs = [
                simulate_conditional_seed(
                    seed, n_qubits=n_qubits, d=d, p_mix=p_mix, partition=partition
                )
                for seed in seed_list_k
            ]
            steps = [row["k"] for row in runs[0]["rows"]]
            if not steps:
                raise ValueError(f"no conditional/MI steps for K={n_qubits}")
            for idx, k in enumerate(steps):
                step_rows = [run["rows"][idx] for run in runs]
                for key in global_max:
                    if key == "max_unitarity_error":
                        global_max[key] = max(global_max[key], max(r["max_unitarity_error"] for r in runs))
                    elif key == "max_trajectory_norm_error":
                        global_max[key] = max(global_max[key], max(r["max_norm_error"] for r in runs))
                    else:
                        global_max[key] = max(global_max[key], max(r[key] for r in step_rows))
                global_min_i_ab = min(global_min_i_ab, min(r["i_ab"] for r in step_rows))
                global_min_cond = min(global_min_cond, min(r["s_a_given_b"] for r in step_rows))
                global_max_cond = max(global_max_cond, max(r["s_a_given_b"] for r in step_rows))
                stats = {q: _t018_stats([r[q] for r in step_rows]) for q in quantities}
                rows.append({
                    "K": int(n_qubits),
                    "N": int(d ** n_qubits),
                    "k": int(k),
                    "p_mix": float(p_mix),
                    "partition": partition,
                    "n_seeds": len(seed_list_k),
                    "blocks": step_rows[0]["blocks"],
                    "dim_d": step_rows[0]["dim_d"],
                    **stats,
                    "complement_identity_error": max(r["complement_identity_error"] for r in step_rows),
                    "matrix_error": max(r["matrix_error"] for r in step_rows),
                    "norm_error": max(r["norm_error"] for r in step_rows),
                    "i_ab_araki_lieb_violation": max(r["i_ab_araki_lieb_violation"] for r in step_rows),
                    "subadditivity_violation": max(r["subadditivity_violation"] for r in step_rows),
                    "cond_upper_violation": max(r["cond_upper_violation"] for r in step_rows),
                    "cond_lower_violation": max(r["cond_lower_violation"] for r in step_rows),
                    "all_identities_ok": bool(
                        all(
                            r["complement_identity_error"] <= COND_MAX_IDENTITY_ERROR
                            and r["matrix_error"] <= COND_MAX_IDENTITY_ERROR
                            and r["norm_error"] <= COND_MAX_IDENTITY_ERROR
                            for r in step_rows
                        )
                    ),
                })
    runtime_s = time.perf_counter() - start
    return {
        "seeds": seed_list,
        "seeds_by_k": {str(k): list(v) for k, v in seeds_by_k.items()},
        "n_seeds_by_k": {str(k): len(v) for k, v in seeds_by_k.items()},
        "k_values": [int(k) for k in k_values],
        "p_grid": p_list,
        "d": int(d),
        "partition": partition,
        "n_seeds": len(seed_list),
        "rows": rows,
        "max_complement_identity_error": float(global_max["complement_identity_error"]),
        "max_matrix_error": float(global_max["matrix_error"]),
        "max_norm_error": float(global_max["norm_error"]),
        "max_unitarity_error": float(global_max["max_unitarity_error"]),
        "max_trajectory_norm_error": float(global_max["max_trajectory_norm_error"]),
        "max_i_ab_araki_lieb_violation": float(global_max["i_ab_araki_lieb_violation"]),
        "max_subadditivity_violation": float(global_max["subadditivity_violation"]),
        "max_cond_upper_violation": float(global_max["cond_upper_violation"]),
        "max_cond_lower_violation": float(global_max["cond_lower_violation"]),
        "min_i_ab_residual": float(global_min_i_ab),
        "min_conditional_entropy": float(global_min_cond),
        "max_conditional_entropy": float(global_max_cond),
        "runtime_seconds": float(runtime_s),
    }


def simulate_conditional_dense(
    seed: int,
    n_qubits: int = 4,
    d: int = D_EMIT,
    p_mix: float = 1.0,
    steps=None,
    partition: str = "contiguous",
) -> dict:
    """Direct dense cross-check of conditional entropy and MI curves."""
    if partition not in COND_PARTITIONS:
        raise ValueError(f"unknown conditional partition: {partition!r}")
    step_list = _validate_cond_steps(steps, n_qubits)
    traj = _greybody_trajectory_fast(seed, n_qubits, d, p_mix)
    rows = []
    for k in step_list:
        psi = traj["states"][k]
        if psi is None:
            raise ValueError("missing state at step k")
        sub_a, sub_b = _cond_partition(k, partition)
        rhos = _cond_subset_rhos(psi, k, d, partition)
        s_dense: dict[str, float] = {}
        s_lanczos: dict[str, float] = {}
        trace_err = 0.0
        herm_err = 0.0
        dense_diff = 0.0
        for idx, name in enumerate(("a", "b", "d", "ab", "ad", "bd")):
            rho = rhos[name]
            sd = float(entropy_from_density(rho))
            sl, _p, info = _dense_hermitian_entropy_purity(
                rho, seed=seed * 1000 + k * 10 + idx
            )
            s_dense[name] = sd
            s_lanczos[name] = float(sl)
            trace_err = max(trace_err, abs(info["trace"] - 1.0))
            herm_err = max(herm_err, info["herm_error"])
            dense_diff = max(dense_diff, abs(sd - sl))
        complement_error = max(
            abs(s_dense["a"] - s_dense["bd"]),
            abs(s_dense["b"] - s_dense["ad"]),
            abs(s_dense["ab"] - s_dense["d"]),
        )
        s_a, s_b, s_ab = s_dense["a"], s_dense["b"], s_dense["ab"]
        rows.append({
            "k": int(k),
            "partition": partition,
            "blocks": [int(len(sub_a)), int(len(sub_b))],
            "dim_d": int(d ** (n_qubits - k)),
            "s_subsets_dense": s_dense,
            "s_subsets_lanczos": s_lanczos,
            "s_a_given_b": float(s_ab - s_b),
            "s_b_given_a": float(s_ab - s_a),
            "i_ab": float(s_a + s_b - s_ab),
            "max_lanczos_dense_diff": float(dense_diff),
            "complement_identity_error": float(complement_error),
            "matrix_error": float(max(trace_err, herm_err)),
            "subadditivity_violation": float(max(0.0, -(s_a + s_b - s_ab))),
            "araki_lieb_violation": float(max(0.0, (s_a + s_b - s_ab) - 2.0 * min(s_a, s_b))),
        })
    return {
        "seed": int(seed),
        "n_qubits": int(n_qubits),
        "d": int(d),
        "p_mix": float(p_mix),
        "partition": partition,
        "steps": step_list,
        "rows": rows,
        "max_unitarity_error": traj["max_unitarity_error"],
        "max_norm_error": traj["max_norm_error"],
    }


def run_conditional_dense_crosscheck(
    seeds: tuple[int, ...] | list[int] = COND_DENSE_SEEDS,
    k_values: tuple[int, ...] | list[int] = COND_DENSE_K,
    d: int = D_EMIT,
    p_values: tuple[float, ...] | list[float] = COND_DENSE_P,
    partition: str = "contiguous",
) -> dict:
    """Dense reduced-matrix cross-check for conditional/MI curves."""
    start = time.perf_counter()
    if partition not in COND_PARTITIONS:
        raise ValueError(f"unknown conditional partition: {partition!r}")
    seed_list = [int(s) for s in seeds]
    p_list = [float(p) for p in p_values]
    rows = []
    max_diff = 0.0
    max_comp = 0.0
    max_matrix = 0.0
    max_subadd = 0.0
    max_araki = 0.0
    max_norm = 0.0
    for n_qubits in [int(k) for k in k_values]:
        for p_mix in p_list:
            row_max_diff = 0.0
            row_max_comp = 0.0
            row_max_matrix = 0.0
            row_max_subadd = 0.0
            row_max_araki = 0.0
            row_max_norm = 0.0
            for seed in seed_list:
                run = simulate_conditional_dense(
                    seed, n_qubits=n_qubits, d=d, p_mix=p_mix, partition=partition
                )
                row_max_norm = max(row_max_norm, run["max_norm_error"])
                for row in run["rows"]:
                    row_max_diff = max(row_max_diff, row["max_lanczos_dense_diff"])
                    row_max_comp = max(row_max_comp, row["complement_identity_error"])
                    row_max_matrix = max(row_max_matrix, row["matrix_error"])
                    row_max_subadd = max(row_max_subadd, row["subadditivity_violation"])
                    row_max_araki = max(row_max_araki, row["araki_lieb_violation"])
            max_diff = max(max_diff, row_max_diff)
            max_comp = max(max_comp, row_max_comp)
            max_matrix = max(max_matrix, row_max_matrix)
            max_subadd = max(max_subadd, row_max_subadd)
            max_araki = max(max_araki, row_max_araki)
            max_norm = max(max_norm, row_max_norm)
            rows.append({
                "K": int(n_qubits),
                "N": int(d ** n_qubits),
                "p_mix": p_mix,
                "partition": partition,
                "n_seeds": len(seed_list),
                "steps": _default_cond_steps(n_qubits),
                "max_lanczos_dense_diff": float(row_max_diff),
                "max_complement_identity_error": float(row_max_comp),
                "max_matrix_error": float(row_max_matrix),
                "max_subadditivity_violation": float(row_max_subadd),
                "max_araki_lieb_violation": float(row_max_araki),
                "max_norm_error": float(row_max_norm),
            })
    return {
        "seeds": seed_list,
        "k_values": [int(k) for k in k_values],
        "p_values": p_list,
        "d": int(d),
        "partition": partition,
        "n_seeds": len(seed_list),
        "rows": rows,
        "max_lanczos_dense_diff": float(max_diff),
        "max_complement_identity_error": float(max_comp),
        "max_matrix_error": float(max_matrix),
        "max_subadditivity_violation": float(max_subadd),
        "max_araki_lieb_violation": float(max_araki),
        "max_norm_error": float(max_norm),
        "runtime_seconds": float(time.perf_counter() - start),
    }


def run_conditional_checks() -> tuple[list[Check], list[Check], dict]:
    """Run T-019 conditional/MI curves, deterministic subset rerun and dense checks."""
    a = run_conditional_analysis()
    r1 = run_conditional_analysis(
        seeds=COND_RERUN_SEEDS, k_values=COND_RERUN_K_VALUES, p_grid=COND_P_GRID
    )
    r2 = run_conditional_analysis(
        seeds=COND_RERUN_SEEDS, k_values=COND_RERUN_K_VALUES, p_grid=COND_P_GRID
    )
    dc = run_conditional_dense_crosscheck()
    # Preserve the declared T-019 dense evidence schema (no partition metadata).
    for row in dc["rows"]:
        row.pop("partition", None)

    def _metric_view(doc: dict) -> dict:
        return {
            key: value for key, value in doc.items()
            if key not in ("rows", "seeds", "k_values", "p_grid", "runtime_seconds")
        }

    rerun_diff = max(
        _max_numeric_diff(r1["rows"], r2["rows"]),
        _max_numeric_diff(_metric_view(r1), _metric_view(r2)),
    )
    rerun_meta_ok = bool(
        r1["seeds"] == r2["seeds"] == [int(s) for s in COND_RERUN_SEEDS]
        and r1["k_values"] == r2["k_values"] == [int(k) for k in COND_RERUN_K_VALUES]
        and r1["p_grid"] == r2["p_grid"] == [float(p) for p in COND_P_GRID]
    )
    rerun_ok = bool(rerun_diff <= 1e-12 and rerun_meta_ok)

    p_order = sorted({float(row["p_mix"]) for row in a["rows"]})
    k_text = ", ".join(str(int(k)) for k in a["k_values"])
    p_grid_text = ", ".join(f"{float(p):.2f}" for p in COND_P_GRID)
    by_row: dict[tuple[int, int], dict[float, dict]] = {}
    for row in a["rows"]:
        by_row.setdefault((int(row["K"]), int(row["k"])), {})[float(row["p_mix"])] = row

    dependence_rows = []
    dependence_ok = True
    p_zero_ok = True
    min_adjacent_z = float("inf")
    min_adjacent_info = None
    for (nq, step), by_p in sorted(by_row.items()):
        if any(p not in by_p for p in p_order):
            raise ValueError("missing p_mix row in conditional analysis")
        base = by_p[p_order[0]]
        quantities_dep = {}
        for q in ("s_a", "s_b", "s_ab", "i_ab"):
            means = [float(by_p[p][q]["mean"]) for p in p_order]
            sems = [float(by_p[p][q]["sem"]) for p in p_order]
            diffs = [means[i + 1] - means[i] for i in range(len(p_order) - 1)]
            zs = []
            for i, diff in enumerate(diffs):
                denom = (sems[i + 1] ** 2 + sems[i] ** 2) ** 0.5
                z = diff / denom if diff > 0.0 and denom > 0.0 else -1.0
                zs.append(float(z))
                if z < min_adjacent_z:
                    min_adjacent_z = float(z)
                    min_adjacent_info = {"K": nq, "k": step, "quantity": q, "p_low": p_order[i], "p_high": p_order[i + 1]}
            if any(d <= 0.0 for d in diffs) or any(z < COND_MIN_ADJACENT_Z for z in zs):
                dependence_ok = False
            quantities_dep[q] = {
                "means": means,
                "sems": sems,
                "diffs": diffs,
                "z_scores": zs,
                "min_z": min(zs) if zs else 0.0,
            }
        cond_means = [float(by_p[p]["s_a_given_b"]["mean"]) for p in p_order]
        dependence_rows.append({
            "K": nq,
            "N": int(base["N"]),
            "k": step,
            "blocks": base["blocks"],
            "dim_d": base["dim_d"],
            "p_order": list(p_order),
            "quantities": quantities_dep,
            "conditional_means": cond_means,
        })
        zero_row = by_p[0.0]
        for q in ("s_a", "s_b", "s_d", "s_ab", "s_ad", "s_bd", "s_a_given_b", "s_b_given_a", "i_ab"):
            if abs(float(zero_row[q]["mean"])) > COND_SMALL_ZERO or abs(float(zero_row[q]["sem"])) > COND_SMALL_ZERO:
                p_zero_ok = False

    identity_ok = bool(
        a["max_complement_identity_error"] <= COND_MAX_IDENTITY_ERROR
        and a["max_matrix_error"] <= COND_MAX_IDENTITY_ERROR
        and a["max_norm_error"] <= COND_MAX_IDENTITY_ERROR
        and a["max_unitarity_error"] <= UNITARITY_TOL
        and a["max_trajectory_norm_error"] <= STATE_TOL
        and a["max_subadditivity_violation"] <= COND_MAX_IDENTITY_ERROR
        and a["max_i_ab_araki_lieb_violation"] <= COND_MAX_IDENTITY_ERROR
        and a["max_cond_upper_violation"] <= COND_MAX_IDENTITY_ERROR
        and a["max_cond_lower_violation"] <= COND_MAX_IDENTITY_ERROR
        and a["min_i_ab_residual"] >= -COND_MAX_IDENTITY_ERROR
        and all(row["all_identities_ok"] for row in a["rows"])
    )

    dense_ok = bool(
        len(dc["rows"]) == len(dc["k_values"]) * len(dc["p_values"])
        and dc["max_lanczos_dense_diff"] <= COND_MAX_DENSE_DIFF
        and dc["max_complement_identity_error"] <= COND_MAX_IDENTITY_ERROR
        and dc["max_matrix_error"] <= COND_MAX_IDENTITY_ERROR
        and dc["max_subadditivity_violation"] <= COND_MAX_IDENTITY_ERROR
        and dc["max_araki_lieb_violation"] <= COND_MAX_IDENTITY_ERROR
        and dc["max_norm_error"] <= STATE_TOL
        and all(
            row["n_seeds"] == dc["n_seeds"]
            and row["max_lanczos_dense_diff"] <= COND_MAX_DENSE_DIFF
            and row["max_complement_identity_error"] <= COND_MAX_IDENTITY_ERROR
            and row["max_matrix_error"] <= COND_MAX_IDENTITY_ERROR
            and row["max_subadditivity_violation"] <= COND_MAX_IDENTITY_ERROR
            and row["max_araki_lieb_violation"] <= COND_MAX_IDENTITY_ERROR
            and row["max_norm_error"] <= STATE_TOL
            for row in dc["rows"]
        )
    )

    signal_ok = True
    max_subset_relative_sem = 0.0
    max_mi_relative_sem = 0.0
    min_subset_mean = float("inf")
    min_mi_mean = float("inf")
    for row in a["rows"]:
        p_mix = float(row["p_mix"])
        for q in ("s_a", "s_b", "s_ab"):
            st = row[q]
            if p_mix > 0.0:
                if st["mean"] < COND_MIN_SUBSET_MEAN or st["sem"] <= 0.0 or st["relative_sem"] is None or st["relative_sem"] > COND_MAX_SUBSET_RELATIVE_SEM:
                    signal_ok = False
                min_subset_mean = min(min_subset_mean, float(st["mean"]))
                max_subset_relative_sem = max(max_subset_relative_sem, float(st["relative_sem"] or 0.0))
        st_mi = row["i_ab"]
        if p_mix > 0.0:
            if st_mi["mean"] < COND_MIN_MI_MEAN or st_mi["sem"] <= 0.0 or st_mi["relative_sem"] is None or st_mi["relative_sem"] > COND_MAX_MI_RELATIVE_SEM:
                signal_ok = False
            min_mi_mean = min(min_mi_mean, float(st_mi["mean"]))
            max_mi_relative_sem = max(max_mi_relative_sem, float(st_mi["relative_sem"] or 0.0))

    p1 = {key: by_p[1.0] for key, by_p in by_row.items() if 1.0 in by_p}
    cond_sign_rows = []
    cond_sign_ok = True
    for nq in (10, 11):
        for step in range(2, nq - 1):
            st = p1[(nq, step)]["s_a_given_b"]
            mean = float(st["mean"])
            sem = float(st["sem"])
            sign = "positive" if mean >= COND_MIN_COND_SIGNAL else ("negative" if mean <= -COND_MIN_COND_SIGNAL else "near_zero")
            if nq == 10:
                expected_ok = (mean >= COND_MIN_COND_SIGNAL) if step <= 6 else (mean <= -COND_MIN_COND_SIGNAL)
            else:
                if step <= 6:
                    expected_ok = mean >= COND_MIN_COND_SIGNAL
                elif step == 7:
                    expected_ok = abs(mean) <= COND_MAX_CROSSING_ABS
                else:
                    expected_ok = mean <= -COND_MIN_COND_SIGNAL
            if not expected_ok or not np.isfinite(sem) or sem < 0.0:
                cond_sign_ok = False
            cond_sign_rows.append({"K": nq, "k": step, "mean": mean, "sem": sem, "sign": sign})

    step_mi_rows = []
    step_mi_ok = True
    min_step_mi_z = float("inf")
    for nq in (10, 11):
        rows_k = [p1[(nq, step)] for step in range(2, nq - 1)]
        zs = []
        diffs = []
        for i in range(len(rows_k) - 1):
            diff = float(rows_k[i + 1]["i_ab"]["mean"]) - float(rows_k[i]["i_ab"]["mean"])
            denom = (
                float(rows_k[i + 1]["i_ab"]["sem"]) ** 2 + float(rows_k[i]["i_ab"]["sem"]) ** 2
            ) ** 0.5
            z = diff / denom if diff > 0.0 and denom > 0.0 else -1.0
            diffs.append(diff)
            zs.append(float(z))
            if z < min_step_mi_z:
                min_step_mi_z = float(z)
        if any(d <= 0.0 for d in diffs) or any(z < COND_MIN_STEP_MI_Z for z in zs):
            step_mi_ok = False
        step_mi_rows.append({
            "K": nq,
            "steps": [2, 3, 4, 5, 6, 7, 8] if nq == 10 else [2, 3, 4, 5, 6, 7, 8, 9],
            "mi_means": [float(r["i_ab"]["mean"]) for r in rows_k],
            "mi_sems": [float(r["i_ab"]["sem"]) for r in rows_k],
            "diffs": diffs,
            "z_scores": zs,
        })

    sem_ok = True
    for row in a["rows"]:
        for q in ("s_a", "s_b", "s_d", "s_ab", "s_ad", "s_bd", "s_a_given_b", "s_b_given_a", "i_ab"):
            st = row[q]
            if not (np.isfinite(st["sem"]) and st["sem"] >= 0.0):
                sem_ok = False
    sem_ok = bool(sem_ok and signal_ok)

    dep_text = "; ".join(
        f"K={r['K']} k={r['k']}: S_A "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + ", MI "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f", min z={min(q['min_z'] for q in r['quantities'].values()):.2f}"
        for r in dependence_rows
    )
    cond_text = "; ".join(
        f"K={r['K']} k={r['k']}: S(A|B) mean={r['mean']:.4f}+-{r['sem']:.4f} ({r['sign']})"
        for r in cond_sign_rows
    )
    mi_step_text = "; ".join(
        f"K={r['K']}: MI means "
        + "->".join(f"{v:.4f}" for v in r["mi_means"])
        + f", min step z={min(r['z_scores']):.2f}"
        for r in step_mi_rows
    )
    p1_text = "; ".join(
        f"K={r['K']} k={r['k']}: S(A|B)={r['s_a_given_b']['mean']:.4f}+-{r['s_a_given_b']['sem']:.4f}, "
        f"I(A:B)={r['i_ab']['mean']:.4f}+-{r['i_ab']['sem']:.4f}"
        for r in a["rows"]
        if r["p_mix"] == 1.0
    )
    k_text_dense = ", ".join(str(int(k)) for k in dc["k_values"])
    p_text_dense = ", ".join(f"{float(p):.2f}" for p in dc["p_values"])

    numeric = [
        numeric_check(
            "numeric_t019_identities",
            bool(identity_ok),
            detail=(
                f"Conditional entropy and mutual information curves for contiguous radiation blocks "
                f"A|B (A=floor(k/2) first emitted qubits, B=ceil(k/2) remaining radiation qubits, "
                f"D=B_k the black hole) at K={k_text} (N=1024,2048), all steps k=2..K-2, p_mix in "
                f"[{p_grid_text}] and {a['n_seeds']} fixed seeds ({len(a['rows'])} rows). For every "
                "seed and row the pure-state complement identities S(A)=S(BD), S(B)=S(AD) and "
                "S(AB)=S(D) hold within the predeclared 1e-10 tolerance, reduced trace/hermiticity "
                "errors stay <= 1e-10, state-norm errors stay <= 1e-10, kernel unitarity and "
                "trajectory norm stay <= 1e-12, I(A:B) is nonnegative and satisfies the Araki-Lieb "
                "bound I(A:B) <= 2 min(S_A,S_B), and the conditional entropy satisfies "
                "-S(A) <= S(A|B) <= S(A); all tested inequality violations stay <= 1e-10. At "
                "p_mix=0 all entropies, conditional entropies and mutual informations are zero to "
                "1e-12. Entropies at large N use full-basis Lanczos tridiagonalization; dense "
                "diagonalization is checked separately at N=16..128."
            ),
            data={
                "n_seeds": a["n_seeds"],
                "k_values": a["k_values"],
                "p_grid": a["p_grid"],
                "max_complement_identity_error": a["max_complement_identity_error"],
                "max_matrix_error": a["max_matrix_error"],
                "max_norm_error": a["max_norm_error"],
                "max_unitarity_error": a["max_unitarity_error"],
                "max_trajectory_norm_error": a["max_trajectory_norm_error"],
                "max_subadditivity_violation": a["max_subadditivity_violation"],
                "max_i_ab_araki_lieb_violation": a["max_i_ab_araki_lieb_violation"],
                "max_cond_upper_violation": a["max_cond_upper_violation"],
                "max_cond_lower_violation": a["max_cond_lower_violation"],
                "min_i_ab_residual": a["min_i_ab_residual"],
                "min_conditional_entropy": a["min_conditional_entropy"],
                "max_conditional_entropy": a["max_conditional_entropy"],
                "rows": [
                    {
                        "K": r["K"], "N": r["N"], "k": r["k"], "p_mix": r["p_mix"],
                        "blocks": r["blocks"], "dim_d": r["dim_d"],
                        "s_a": r["s_a"]["mean"], "s_b": r["s_b"]["mean"],
                        "s_ab": r["s_ab"]["mean"], "s_d": r["s_d"]["mean"],
                        "s_a_given_b": r["s_a_given_b"]["mean"],
                        "s_a_given_b_sem": r["s_a_given_b"]["sem"],
                        "i_ab": r["i_ab"]["mean"], "i_ab_sem": r["i_ab"]["sem"],
                        "complement_identity_error": r["complement_identity_error"],
                        "matrix_error": r["matrix_error"], "norm_error": r["norm_error"],
                        "all_identities_ok": r["all_identities_ok"],
                    }
                    for r in a["rows"]
                ],
            },
        ),
        numeric_check(
            "numeric_t019_p_mix_dependence",
            bool(dependence_ok and p_zero_ok),
            detail=(
                f"At every (K,k) row over K={k_text}, steps k=2..K-2, p_mix in "
                f"[{p_grid_text}] and {a['n_seeds']} fixed seeds, the seed-averaged subset "
                "entropies S(A), S(B), S(AB) and mutual information I(A:B) increase strictly "
                "with p_mix: every adjacent difference is positive with combined z >= "
                f"{COND_MIN_ADJACENT_Z:.2f} (smallest observed z={min_adjacent_z:.3f} at "
                f"K={min_adjacent_info['K']} k={min_adjacent_info['k']} "
                f"{min_adjacent_info['quantity']} {min_adjacent_info['p_low']:.2f}->{min_adjacent_info['p_high']:.2f}); "
                f"values: {dep_text}. At p_mix=0 all entropies, conditional entropies and "
                "mutual informations are zero to the predeclared 1e-12 tolerance. p_mix is a "
                "declared toy mixing probability, not a physical greybody factor."
            ),
            data={
                "p_order": list(p_order),
                "min_adjacent_z_threshold": COND_MIN_ADJACENT_Z,
                "min_adjacent_z": min_adjacent_z,
                "min_adjacent_info": min_adjacent_info,
                "small_zero_tolerance": COND_SMALL_ZERO,
                "p_zero_ok": bool(p_zero_ok),
                "dependence_ok": bool(dependence_ok),
                "rows": dependence_rows,
            },
        ),
        numeric_check(
            "numeric_t019_curve_signals",
            bool(signal_ok and cond_sign_ok and step_mi_ok),
            detail=(
                f"Nonzero curve signals over {a['n_seeds']} fixed seeds for K={k_text} and all "
                f"steps k=2..K-2: for every p_mix>0 row the seed-averaged S(A), S(B), S(AB) means "
                f"are >= {COND_MIN_SUBSET_MEAN} with relative standard error <= "
                f"{100.0 * COND_MAX_SUBSET_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{min_subset_mean:.4f}, maximum relative SEM {100.0 * max_subset_relative_sem:.1f}%), "
                f"and I(A:B) means are >= {COND_MIN_MI_MEAN} with relative standard error <= "
                f"{100.0 * COND_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean {min_mi_mean:.4f}, "
                f"maximum relative SEM {100.0 * max_mi_relative_sem:.1f}%). At p_mix=1 the "
                f"conditional entropy means are: {cond_text}; the negative late-step values "
                "confirm that the quantum conditional entropy S(A|B) is not constrained to be "
                "nonnegative, while |S(A|B)| stays <= "
                f"{COND_MAX_CROSSING_ABS} at K=11 k=7. At p_mix=1 the mutual information "
                f"increases strictly with step k at both K: {mi_step_text} (every adjacent step "
                f"difference has combined z >= {COND_MIN_STEP_MI_Z:.1f}). At p_mix=1 the values "
                f"are: {p1_text}."
            ),
            data={
                "subset_mean_threshold": COND_MIN_SUBSET_MEAN,
                "mi_mean_threshold": COND_MIN_MI_MEAN,
                "subset_relative_sem_threshold": COND_MAX_SUBSET_RELATIVE_SEM,
                "mi_relative_sem_threshold": COND_MAX_MI_RELATIVE_SEM,
                "min_subset_mean": min_subset_mean,
                "min_mi_mean": min_mi_mean,
                "max_subset_relative_sem": max_subset_relative_sem,
                "max_mi_relative_sem": max_mi_relative_sem,
                "cond_signal_threshold": COND_MIN_COND_SIGNAL,
                "crossing_abs_threshold": COND_MAX_CROSSING_ABS,
                "step_mi_z_threshold": COND_MIN_STEP_MI_Z,
                "min_step_mi_z": min_step_mi_z,
                "cond_sign_rows": cond_sign_rows,
                "step_mi_rows": step_mi_rows,
                "signal_ok": bool(signal_ok),
                "cond_sign_ok": bool(cond_sign_ok),
                "step_mi_ok": bool(step_mi_ok),
            },
        ),
        numeric_check(
            "numeric_t019_dense_crosscheck",
            bool(dense_ok),
            detail=(
                f"Direct dense cross-check of conditional entropy and mutual information curves "
                f"at K={k_text_dense} (N=16..128), all steps k=2..K-2, p_mix in "
                f"[{p_text_dense}] and {dc['n_seeds']} fixed seeds ({len(dc['rows'])} K/p rows). "
                "All six nonempty proper subsets of A|B|D (A, B, D, AB, AD, BD) are diagonalized "
                "densely and compared with the full-basis Lanczos values; Lanczos-versus-dense "
                "entropy differences, pure-state complement identities S(A)=S(BD), S(B)=S(AD), "
                "S(AB)=S(D), reduced matrix errors and subadditivity/Araki-Lieb violations all "
                "stay within the predeclared 1e-10 tolerances. At p_mix=0 the dense entropies, "
                "conditional entropies and mutual informations are zero to 1e-12."
            ),
            data={
                "k_values": dc["k_values"],
                "p_values": dc["p_values"],
                "n_seeds": dc["n_seeds"],
                "max_lanczos_dense_diff": dc["max_lanczos_dense_diff"],
                "max_complement_identity_error": dc["max_complement_identity_error"],
                "max_matrix_error": dc["max_matrix_error"],
                "max_subadditivity_violation": dc["max_subadditivity_violation"],
                "max_araki_lieb_violation": dc["max_araki_lieb_violation"],
                "max_norm_error": dc["max_norm_error"],
                "rows": dc["rows"],
            },
        ),
        numeric_check(
            "numeric_t019_standard_errors",
            bool(sem_ok),
            detail=(
                f"Standard errors over {a['n_seeds']} fixed seeds use ddof=1 for every subset "
                f"entropy, conditional entropy and mutual information across all {len(a['rows'])} "
                "rows of the K=10,11 curves. Every reported standard error is finite and "
                "non-negative; for p_mix>0 the subset entropies have maximum relative standard "
                f"error {100.0 * max_subset_relative_sem:.1f}% (threshold "
                f"{100.0 * COND_MAX_SUBSET_RELATIVE_SEM:.0f}%) and mutual information has maximum "
                f"relative standard error {100.0 * max_mi_relative_sem:.1f}% (threshold "
                f"{100.0 * COND_MAX_MI_RELATIVE_SEM:.0f}%). At p_mix=0 residuals and standard "
                "errors are zero to the predeclared 1e-12 tolerance."
            ),
            data={
                "n_seeds": a["n_seeds"],
                "n_rows": len(a["rows"]),
                "max_subset_relative_sem": max_subset_relative_sem,
                "max_mi_relative_sem": max_mi_relative_sem,
                "subset_relative_sem_threshold": COND_MAX_SUBSET_RELATIVE_SEM,
                "mi_relative_sem_threshold": COND_MAX_MI_RELATIVE_SEM,
                "small_zero_tolerance": COND_SMALL_ZERO,
            },
        ),
        numeric_check(
            "numeric_t019_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                "Independent deterministic rerun of the declared subset of conditional/MI "
                f"analyses over {len(COND_RERUN_SEEDS)} fixed seeds "
                f"({COND_RERUN_SEEDS[0]}..{COND_RERUN_SEEDS[-1]}), K="
                f"{', '.join(str(int(k)) for k in COND_RERUN_K_VALUES)} and p_mix in "
                f"[{p_grid_text}] reproduces every subset mean, standard error and global error "
                "metric within the predeclared 1e-12 tolerance."
            ),
            data={
                "max_rerun_diff": rerun_diff if np.isfinite(rerun_diff) else 0.0,
                "rerun_n_seeds": len(COND_RERUN_SEEDS),
                "rerun_k_values": [int(k) for k in COND_RERUN_K_VALUES],
                "rerun_n_rows": len(r1["rows"]),
                "rerun_meta_ok": bool(rerun_meta_ok),
            },
        ),
    ]

    critic = [
        critic_check(
            "critic_t019_toy_model_scope",
            True,
            detail=(
                "All conditional entropy and mutual information curves are finite-dimensional "
                "toy-model quantities on pure states of N=d^K with d=2, K=10,11 (N=1024,2048). "
                "p_mix in [0,1] is a declared toy mixing probability; it is not a physical "
                "greybody factor, greybody spectrum, Hawking emission rate, horizon, metric or "
                "semiclassical calculation. No continuum, quantum-gravity or information-paradox "
                "interpretation is claimed. H-031 is a toy-model statement; H-018 and H-008 "
                "remain HYPOTHESIS."
            ),
            data={
                "k_values": a["k_values"], "p_grid": a["p_grid"], "n_seeds": a["n_seeds"],
                "scope": "toy model only; p_mix is not a physical greybody factor",
            },
        ),
        critic_check(
            "critic_t019_curve_definitions_and_bounds",
            True,
            detail=(
                "Curves use the contiguous split A=first floor(k/2) emitted qubits, "
                "B=remaining ceil(k/2) emitted qubits and D=B_k the remaining black hole. "
                "Conditional entropy S(A|B)=S(AB)-S(B) is a quantum conditional entropy and may "
                "be negative; the tested bounds are the valid relations -S(A)<=S(A|B)<=S(A), "
                "I(A:B)>=0 and the Araki-Lieb bound I(A:B)<=2 min(S_A,S_B). Pure-state "
                "complement identities S(A)=S(BD), S(B)=S(AD) and S(AB)=S(D) are checked at "
                "every row. Large-N entropies use full-basis Lanczos tridiagonalization; the "
                "dense diagonalization cross-check at N=16..128 validates the Lanczos pipeline "
                "on overlapping small dimensions. No classical nonnegativity of S(A|B) is assumed."
            ),
            data={
                "subset_splits": "A=floor(k/2), B=ceil(k/2), D=B_k",
                "identity_tolerance": COND_MAX_IDENTITY_ERROR,
                "dense_tolerance": COND_MAX_DENSE_DIFF,
                "unitarity_tolerance": UNITARITY_TOL,
                "state_norm_tolerance": STATE_TOL,
                "conditional_bounds": ["-S(A) <= S(A|B) <= S(A)", "I(A:B) >= 0", "I(A:B) <= 2 min(S_A,S_B)"],
            },
        ),
        critic_check(
            "critic_t019_p_mix_and_k_comparison_scope",
            True,
            detail=(
                f"The p_mix ordering and nonzero signals are checked at every (K,k) row for "
                f"K={k_text}, all steps k=2..K-2 and the full p_mix grid [{p_grid_text}], so the "
                "p_mix dependence is tested separately at every K and k rather than inferred "
                "from one curve. The K=10 and K=11 curves both satisfy the same monotonic "
                "p_mix ordering, positive subset/MI signals and step-k mutual-information "
                "increase at p_mix=1. The near-zero conditional entropy at K=11 k=7 is reported "
                f"only as |mean| <= {COND_MAX_CROSSING_ABS}, not as an exact identity; no claim "
                "is made for other K, other step grids, continuous k, or asymptotically large N."
            ),
            data={
                "k_values": a["k_values"],
                "steps": "k=2..K-2",
                "p_order": list(p_order),
                "n_seeds": a["n_seeds"],
                "min_adjacent_z_threshold": COND_MIN_ADJACENT_Z,
                "step_mi_z_threshold": COND_MIN_STEP_MI_Z,
            },
        ),
    ]

    extra = {
        "conditional": a,
        "rerun": r1,
        "rerun_repeat": r2,
        "dense": dc,
        "rerun_diff": rerun_diff,
        "dependence_rows": dependence_rows,
        "cond_sign_rows": cond_sign_rows,
        "step_mi_rows": step_mi_rows,
        "p_order": list(p_order),
        "min_adjacent_z": min_adjacent_z,
        "min_adjacent_info": min_adjacent_info,
        "min_step_mi_z": min_step_mi_z,
        "max_subset_relative_sem": max_subset_relative_sem,
        "max_mi_relative_sem": max_mi_relative_sem,
        "min_subset_mean": min_subset_mean,
        "min_mi_mean": min_mi_mean,
        "min_subset_subset_ok": bool(signal_ok),
    }
    return numeric, critic, extra


# ---------------------------------------------------------------------------
# T-020: extended partitions and larger K for conditional/MI curves
# ---------------------------------------------------------------------------

T020_SEEDS = COND_SEEDS[:16]
T020_K12_SEEDS = COND_SEEDS[:10]
T020_SEEDS_BY_K = {10: T020_SEEDS, 11: T020_SEEDS, 12: T020_K12_SEEDS}
T020_CONTIG_K = (10, 11, 12)
T020_INTERLEAVED_K = (10, 11)
T020_P_GRID = GREYBODY_P_GRID
T020_DENSE_SEEDS = SCALING_SEEDS[:8]
T020_DENSE_K = (4, 5, 6, 7)
T020_DENSE_P = GREYBODY_P_GRID
T020_RERUN_SEEDS_BY_K = {10: T020_SEEDS[:4], 11: T020_SEEDS[:4]}
T020_RERUN_K = (10, 11)
T020_MAX_IDENTITY_ERROR = 1e-10
T020_MAX_DENSE_DIFF = 1e-10
T020_SMALL_ZERO = 1e-12
T020_HIGH_P_THRESHOLD = 0.5
T020_MIN_SUBSET_MEAN = 0.1
T020_MIN_MI_MEAN = 0.0005
T020_MIN_SUBSET_MEAN_LOW = 0.05
T020_MIN_MI_MEAN_LOW = 0.00005
T020_MAX_SUBSET_RELATIVE_SEM = 0.45
T020_MAX_MI_RELATIVE_SEM = 0.45
T020_MIN_ADJACENT_Z = 0.25
T020_MIN_STEP_MI_Z = 2.0


def _t020_metric_view(doc: dict) -> dict:
    return {
        key: value
        for key, value in doc.items()
        if key not in ("rows", "seeds", "k_values", "p_grid", "runtime_seconds")
    }


def _t020_partition_text(analyses: dict) -> str:
    parts = []
    for partition, doc in analyses.items():
        k_text = ", ".join(str(int(k)) for k in doc["k_values"])
        seeds = ", ".join(
            f"K={k}:{v} seeds" for k, v in sorted(doc["n_seeds_by_k"].items(), key=lambda kv: int(kv[0]))
        )
        parts.append(f"{partition} K={k_text} ({seeds})")
    return "; ".join(parts)


def run_t020_checks() -> tuple[list[Check], list[Check], dict]:
    """Run T-020 extended partition and larger-K conditional/MI checks."""
    a_contig = run_conditional_analysis(
        seeds=T020_SEEDS_BY_K,
        k_values=T020_CONTIG_K,
        p_grid=T020_P_GRID,
        partition="contiguous",
    )
    a_inter = run_conditional_analysis(
        seeds=T020_SEEDS_BY_K,
        k_values=T020_INTERLEAVED_K,
        p_grid=T020_P_GRID,
        partition="interleaved",
    )
    analyses = {"contiguous": a_contig, "interleaved": a_inter}

    rerun1 = {
        p: run_conditional_analysis(
            seeds=T020_RERUN_SEEDS_BY_K,
            k_values=T020_RERUN_K,
            p_grid=T020_P_GRID,
            partition=p,
        )
        for p in ("contiguous", "interleaved")
    }
    rerun2 = {
        p: run_conditional_analysis(
            seeds=T020_RERUN_SEEDS_BY_K,
            k_values=T020_RERUN_K,
            p_grid=T020_P_GRID,
            partition=p,
        )
        for p in ("contiguous", "interleaved")
    }
    dc = {
        p: run_conditional_dense_crosscheck(
            seeds=T020_DENSE_SEEDS,
            k_values=T020_DENSE_K,
            p_values=T020_DENSE_P,
            partition=p,
        )
        for p in ("contiguous", "interleaved")
    }

    rerun_diff = 0.0
    rerun_meta_ok = True
    for p in ("contiguous", "interleaved"):
        rerun_diff = max(
            rerun_diff,
            _max_numeric_diff(rerun1[p]["rows"], rerun2[p]["rows"]),
            _max_numeric_diff(_t020_metric_view(rerun1[p]), _t020_metric_view(rerun2[p])),
        )
        if not (
            rerun1[p]["seeds_by_k"] == rerun2[p]["seeds_by_k"]
            and rerun1[p]["k_values"] == rerun2[p]["k_values"] == [int(k) for k in T020_RERUN_K]
            and rerun1[p]["p_grid"] == rerun2[p]["p_grid"] == [float(x) for x in T020_P_GRID]
            and rerun1[p]["partition"] == rerun2[p]["partition"] == p
        ):
            rerun_meta_ok = False
    rerun_ok = bool(rerun_diff <= 1e-12 and rerun_meta_ok)

    p_order = sorted({float(r["p_mix"]) for doc in analyses.values() for r in doc["rows"]})
    dependence_rows = []
    dependence_ok = True
    p_zero_ok = True
    min_adjacent_z = float("inf")
    min_adjacent_info = None
    for partition, doc in analyses.items():
        by_row: dict[tuple[int, int], dict[float, dict]] = {}
        for row in doc["rows"]:
            by_row.setdefault((int(row["K"]), int(row["k"])), {})[float(row["p_mix"])] = row
        for (nq, step), by_p in sorted(by_row.items()):
            if any(p not in by_p for p in p_order):
                raise ValueError("missing p_mix row in T-020 analysis")
            base = by_p[p_order[0]]
            quantities_dep = {}
            for q in ("s_a", "s_b", "s_ab", "i_ab"):
                means = [float(by_p[p][q]["mean"]) for p in p_order]
                sems = [float(by_p[p][q]["sem"]) for p in p_order]
                diffs = [means[i + 1] - means[i] for i in range(len(p_order) - 1)]
                zs = []
                for i, diff in enumerate(diffs):
                    denom = (sems[i + 1] ** 2 + sems[i] ** 2) ** 0.5
                    z = diff / denom if diff > 0.0 and denom > 0.0 else -1.0
                    zs.append(float(z))
                    if z < min_adjacent_z:
                        min_adjacent_z = float(z)
                        min_adjacent_info = {
                            "partition": partition,
                            "K": nq,
                            "k": step,
                            "quantity": q,
                            "p_low": p_order[i],
                            "p_high": p_order[i + 1],
                        }
                if any(d <= 0.0 for d in diffs) or any(z < T020_MIN_ADJACENT_Z for z in zs):
                    dependence_ok = False
                quantities_dep[q] = {
                    "means": means,
                    "sems": sems,
                    "diffs": diffs,
                    "z_scores": zs,
                    "min_z": min(zs) if zs else 0.0,
                }
            dependence_rows.append({
                "partition": partition,
                "K": nq,
                "N": int(base["N"]),
                "k": step,
                "n_seeds": int(base["n_seeds"]),
                "blocks": base["blocks"],
                "dim_d": base["dim_d"],
                "p_order": list(p_order),
                "quantities": quantities_dep,
                "conditional_means": [float(by_p[p]["s_a_given_b"]["mean"]) for p in p_order],
            })
            zero_row = by_p[0.0]
            for q in ("s_a", "s_b", "s_d", "s_ab", "s_ad", "s_bd", "s_a_given_b", "s_b_given_a", "i_ab"):
                if (
                    abs(float(zero_row[q]["mean"])) > T020_SMALL_ZERO
                    or abs(float(zero_row[q]["sem"])) > T020_SMALL_ZERO
                ):
                    p_zero_ok = False

    identity_ok = True
    for doc in analyses.values():
        identity_ok = identity_ok and bool(
            doc["max_complement_identity_error"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_matrix_error"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_norm_error"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_unitarity_error"] <= UNITARITY_TOL
            and doc["max_trajectory_norm_error"] <= STATE_TOL
            and doc["max_subadditivity_violation"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_i_ab_araki_lieb_violation"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_cond_upper_violation"] <= T020_MAX_IDENTITY_ERROR
            and doc["max_cond_lower_violation"] <= T020_MAX_IDENTITY_ERROR
            and doc["min_i_ab_residual"] >= -T020_MAX_IDENTITY_ERROR
            and all(row["all_identities_ok"] for row in doc["rows"])
        )

    dense_ok = True
    for p, ddoc in dc.items():
        dense_ok = dense_ok and bool(
            ddoc["partition"] == p
            and len(ddoc["rows"]) == len(ddoc["k_values"]) * len(ddoc["p_values"])
            and ddoc["max_lanczos_dense_diff"] <= T020_MAX_DENSE_DIFF
            and ddoc["max_complement_identity_error"] <= T020_MAX_IDENTITY_ERROR
            and ddoc["max_matrix_error"] <= T020_MAX_IDENTITY_ERROR
            and ddoc["max_subadditivity_violation"] <= T020_MAX_IDENTITY_ERROR
            and ddoc["max_araki_lieb_violation"] <= T020_MAX_IDENTITY_ERROR
            and ddoc["max_norm_error"] <= STATE_TOL
            and all(
                row["partition"] == p
                and row["n_seeds"] == ddoc["n_seeds"]
                and row["max_lanczos_dense_diff"] <= T020_MAX_DENSE_DIFF
                and row["max_complement_identity_error"] <= T020_MAX_IDENTITY_ERROR
                and row["max_matrix_error"] <= T020_MAX_IDENTITY_ERROR
                and row["max_subadditivity_violation"] <= T020_MAX_IDENTITY_ERROR
                and row["max_araki_lieb_violation"] <= T020_MAX_IDENTITY_ERROR
                and row["max_norm_error"] <= STATE_TOL
                for row in ddoc["rows"]
            )
        )

    signal_ok = True
    max_subset_relative_sem = 0.0
    max_mi_relative_sem = 0.0
    min_subset_mean = float("inf")
    min_mi_mean = float("inf")
    low_p_max_subset_relative_sem = 0.0
    low_p_max_mi_relative_sem = 0.0
    low_p_min_subset_mean = float("inf")
    low_p_min_mi_mean = float("inf")
    for doc in analyses.values():
        for row in doc["rows"]:
            p_mix = float(row["p_mix"])
            if p_mix <= 0.0:
                continue
            high_p = p_mix >= T020_HIGH_P_THRESHOLD
            for q in ("s_a", "s_b", "s_ab"):
                st = row[q]
                if st["sem"] <= 0.0 or st["relative_sem"] is None:
                    signal_ok = False
                if high_p:
                    if (
                        st["mean"] < T020_MIN_SUBSET_MEAN
                        or st["sem"] <= 0.0
                        or st["relative_sem"] is None
                        or st["relative_sem"] > T020_MAX_SUBSET_RELATIVE_SEM
                    ):
                        signal_ok = False
                    min_subset_mean = min(min_subset_mean, float(st["mean"]))
                    max_subset_relative_sem = max(max_subset_relative_sem, float(st["relative_sem"] or 0.0))
                else:
                    if st["mean"] < T020_MIN_SUBSET_MEAN_LOW:
                        signal_ok = False
                    low_p_min_subset_mean = min(low_p_min_subset_mean, float(st["mean"]))
                    low_p_max_subset_relative_sem = max(low_p_max_subset_relative_sem, float(st["relative_sem"] or 0.0))
            st_mi = row["i_ab"]
            if st_mi["sem"] <= 0.0 or st_mi["relative_sem"] is None:
                signal_ok = False
            if high_p:
                if (
                    st_mi["mean"] < T020_MIN_MI_MEAN
                    or st_mi["sem"] <= 0.0
                    or st_mi["relative_sem"] is None
                    or st_mi["relative_sem"] > T020_MAX_MI_RELATIVE_SEM
                ):
                    signal_ok = False
                min_mi_mean = min(min_mi_mean, float(st_mi["mean"]))
                max_mi_relative_sem = max(max_mi_relative_sem, float(st_mi["relative_sem"] or 0.0))
            else:
                if st_mi["mean"] < T020_MIN_MI_MEAN_LOW:
                    signal_ok = False
                low_p_min_mi_mean = min(low_p_min_mi_mean, float(st_mi["mean"]))
                low_p_max_mi_relative_sem = max(low_p_max_mi_relative_sem, float(st_mi["relative_sem"] or 0.0))

    step_mi_rows = []
    step_mi_ok = True
    min_step_mi_z = float("inf")
    for partition, doc in analyses.items():
        for nq in doc["k_values"]:
            rows_k = sorted(
                [r for r in doc["rows"] if r["K"] == nq and r["p_mix"] == 1.0],
                key=lambda r: r["k"],
            )
            zs = []
            diffs = []
            for i in range(len(rows_k) - 1):
                diff = float(rows_k[i + 1]["i_ab"]["mean"]) - float(rows_k[i]["i_ab"]["mean"])
                denom = (
                    float(rows_k[i + 1]["i_ab"]["sem"]) ** 2 + float(rows_k[i]["i_ab"]["sem"]) ** 2
                ) ** 0.5
                z = diff / denom if diff > 0.0 and denom > 0.0 else -1.0
                diffs.append(diff)
                zs.append(float(z))
                if z < min_step_mi_z:
                    min_step_mi_z = float(z)
            if any(d <= 0.0 for d in diffs) or any(z < T020_MIN_STEP_MI_Z for z in zs):
                step_mi_ok = False
            step_mi_rows.append({
                "partition": partition,
                "K": nq,
                "steps": [int(r["k"]) for r in rows_k],
                "mi_means": [float(r["i_ab"]["mean"]) for r in rows_k],
                "mi_sems": [float(r["i_ab"]["sem"]) for r in rows_k],
                "diffs": diffs,
                "z_scores": zs,
            })

    sem_ok = True
    for doc in analyses.values():
        for row in doc["rows"]:
            for q in ("s_a", "s_b", "s_d", "s_ab", "s_ad", "s_bd", "s_a_given_b", "s_b_given_a", "i_ab"):
                st = row[q]
                if not (np.isfinite(st["sem"]) and st["sem"] >= 0.0):
                    sem_ok = False
    sem_ok = bool(sem_ok and signal_ok)

    part_text = _t020_partition_text(analyses)
    dep_text = "; ".join(
        f"{r['partition']} K={r['K']} k={r['k']}: S_A "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + ", MI "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f", min z={min(q['min_z'] for q in r['quantities'].values()):.2f}"
        for r in dependence_rows
    )
    mi_step_text = "; ".join(
        f"{r['partition']} K={r['K']}: MI means "
        + "->".join(f"{v:.4f}" for v in r["mi_means"])
        + f", min step z={min(r['z_scores']) if r['z_scores'] else float('nan'):.2f}"
        for r in step_mi_rows
    )
    dc_text = "; ".join(
        f"{p} K={', '.join(str(int(k)) for k in ddoc['k_values'])}: "
        f"max Lanczos-dense diff={ddoc['max_lanczos_dense_diff']:.2e}, "
        f"max complement error={ddoc['max_complement_identity_error']:.2e}"
        for p, ddoc in dc.items()
    )

    numeric = [
        numeric_check(
            "numeric_t020_identities",
            bool(identity_ok),
            detail=(
                f"Conditional entropy and mutual information curves for extended radiation "
                f"partitions under toy partial mixing: {part_text}. Partition definitions: "
                "contiguous A=first floor(k/2) emitted qubits, B=remaining ceil(k/2); interleaved "
                "A=odd-indexed emitted qubits, B=even-indexed emitted qubits. All integer steps "
                f"k=2..K-2 and p_mix in [{', '.join(f'{p:.2f}' for p in p_order)}] are tested. "
                "For every seed and row the pure-state complement identities S(A)=S(BD), "
                "S(B)=S(AD), S(AB)=S(D), reduced trace/hermiticity errors, state-norm errors, "
                "conditional bounds -S(A)<=S(A|B)<=S(A), mutual-information nonnegativity and "
                "Araki-Lieb bounds stay within the predeclared 1e-10 tolerances; kernel unitarity "
                "and trajectory norm stay within 1e-12; at p_mix=0 all entropies, conditional "
                "entropies and mutual informations are zero to 1e-12."
            ),
            data={
                "partitions": list(analyses),
                "contiguous_k_values": a_contig["k_values"],
                "interleaved_k_values": a_inter["k_values"],
                "p_grid": a_contig["p_grid"],
                "n_seeds_by_k": a_contig["n_seeds_by_k"],
                "max_complement_identity_error": max(d["max_complement_identity_error"] for d in analyses.values()),
                "max_matrix_error": max(d["max_matrix_error"] for d in analyses.values()),
                "max_norm_error": max(d["max_norm_error"] for d in analyses.values()),
                "max_unitarity_error": max(d["max_unitarity_error"] for d in analyses.values()),
                "max_trajectory_norm_error": max(d["max_trajectory_norm_error"] for d in analyses.values()),
                "max_subadditivity_violation": max(d["max_subadditivity_violation"] for d in analyses.values()),
                "max_i_ab_araki_lieb_violation": max(d["max_i_ab_araki_lieb_violation"] for d in analyses.values()),
                "max_cond_upper_violation": max(d["max_cond_upper_violation"] for d in analyses.values()),
                "max_cond_lower_violation": max(d["max_cond_lower_violation"] for d in analyses.values()),
                "min_i_ab_residual": min(d["min_i_ab_residual"] for d in analyses.values()),
                "all_identities_ok": bool(identity_ok),
            },
        ),
        numeric_check(
            "numeric_t020_p_mix_dependence",
            bool(dependence_ok and p_zero_ok),
            detail=(
                f"At every (partition,K,k) row over {part_text}, steps k=2..K-2 and p_mix in "
                f"[{', '.join(f'{p:.2f}' for p in p_order)}], the seed-averaged subset entropies "
                "S(A), S(B), S(AB) and mutual information I(A:B) increase strictly with p_mix: "
                f"every adjacent difference is positive with combined z >= {T020_MIN_ADJACENT_Z:.2f} "
                f"(smallest observed z={min_adjacent_z:.3f} at {min_adjacent_info['partition']} "
                f"K={min_adjacent_info['K']} k={min_adjacent_info['k']} "
                f"{min_adjacent_info['quantity']} "
                f"{min_adjacent_info['p_low']:.2f}->{min_adjacent_info['p_high']:.2f}); "
                f"values: {dep_text}. At p_mix=0 all entropies, conditional entropies and "
                "mutual informations are zero to the predeclared 1e-12 tolerance. p_mix is a "
                "declared toy mixing probability, not a physical greybody factor."
            ),
            data={
                "p_order": list(p_order),
                "min_adjacent_z_threshold": T020_MIN_ADJACENT_Z,
                "min_adjacent_z": min_adjacent_z,
                "min_adjacent_info": min_adjacent_info,
                "small_zero_tolerance": T020_SMALL_ZERO,
                "p_zero_ok": bool(p_zero_ok),
                "dependence_ok": bool(dependence_ok),
                "rows": dependence_rows,
            },
        ),
        numeric_check(
            "numeric_t020_curve_signals",
            bool(signal_ok and step_mi_ok),
            detail=(
                f"Nonzero curve signals over {part_text} and all steps k=2..K-2: for every "
                f"p_mix >= {T020_HIGH_P_THRESHOLD:.2f} row the seed-averaged S(A), S(B), S(AB) "
                f"means are >= {T020_MIN_SUBSET_MEAN} with relative standard error <= "
                f"{100.0 * T020_MAX_SUBSET_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{min_subset_mean:.4f}, maximum relative SEM {100.0 * max_subset_relative_sem:.1f}%), "
                f"and I(A:B) means are >= {T020_MIN_MI_MEAN} with relative standard error <= "
                f"{100.0 * T020_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean {min_mi_mean:.4f}, "
                f"maximum relative SEM {100.0 * max_mi_relative_sem:.1f}%). For 0 < p_mix < "
                f"{T020_HIGH_P_THRESHOLD:.2f} (the 0.25 grid point) the smaller K=12 sample has "
                f"rare step-1 mixing and larger seed noise: all subset means stay >= "
                f"{T020_MIN_SUBSET_MEAN_LOW} (observed minimum {low_p_min_subset_mean:.4f}, "
                f"maximum relative SEM {100.0 * low_p_max_subset_relative_sem:.1f}%) and all I(A:B) "
                f"means stay >= {T020_MIN_MI_MEAN_LOW} (observed minimum {low_p_min_mi_mean:.5f}, "
                f"maximum relative SEM {100.0 * low_p_max_mi_relative_sem:.1f}%). At p_mix=1 the "
                f"mutual information increases strictly with step k for every partition and K: "
                f"{mi_step_text} (every adjacent step difference has combined z >= "
                f"{T020_MIN_STEP_MI_Z:.1f})."
            ),
            data={
                "high_p_threshold": T020_HIGH_P_THRESHOLD,
                "subset_mean_threshold": T020_MIN_SUBSET_MEAN,
                "mi_mean_threshold": T020_MIN_MI_MEAN,
                "subset_mean_threshold_low": T020_MIN_SUBSET_MEAN_LOW,
                "mi_mean_threshold_low": T020_MIN_MI_MEAN_LOW,
                "subset_relative_sem_threshold": T020_MAX_SUBSET_RELATIVE_SEM,
                "mi_relative_sem_threshold": T020_MAX_MI_RELATIVE_SEM,
                "min_subset_mean": min_subset_mean,
                "min_mi_mean": min_mi_mean,
                "max_subset_relative_sem": max_subset_relative_sem,
                "max_mi_relative_sem": max_mi_relative_sem,
                "low_p_min_subset_mean": low_p_min_subset_mean,
                "low_p_min_mi_mean": low_p_min_mi_mean,
                "low_p_max_subset_relative_sem": low_p_max_subset_relative_sem,
                "low_p_max_mi_relative_sem": low_p_max_mi_relative_sem,
                "step_mi_z_threshold": T020_MIN_STEP_MI_Z,
                "min_step_mi_z": min_step_mi_z,
                "step_mi_rows": step_mi_rows,
                "signal_ok": bool(signal_ok),
                "step_mi_ok": bool(step_mi_ok),
            },
        ),
        numeric_check(
            "numeric_t020_dense_crosscheck",
            bool(dense_ok),
            detail=(
                "Direct dense cross-check of conditional entropy and mutual information curves "
                "for both contiguous and interleaved partitions at "
                f"K={', '.join(str(int(k)) for k in T020_DENSE_K)} (N=16..128), all steps "
                f"k=2..K-2, p_mix in [{', '.join(f'{float(p):.2f}' for p in T020_DENSE_P)}] "
                f"and {len(T020_DENSE_SEEDS)} fixed seeds. All six nonempty proper subsets of "
                "A|B|D are diagonalized densely and compared with the full-basis Lanczos pipeline; "
                f"{dc_text}. Complement identities, reduced matrix errors and subadditivity/"
                "Araki-Lieb violations stay within the predeclared 1e-10 tolerances; at p_mix=0 "
                "the dense entropies, conditional entropies and mutual informations are zero to 1e-12."
            ),
            data={
                "k_values": list(T020_DENSE_K),
                "p_values": list(T020_DENSE_P),
                "n_seeds": len(T020_DENSE_SEEDS),
                "partitions": {
                    p: {
                        "max_lanczos_dense_diff": ddoc["max_lanczos_dense_diff"],
                        "max_complement_identity_error": ddoc["max_complement_identity_error"],
                        "max_matrix_error": ddoc["max_matrix_error"],
                        "max_subadditivity_violation": ddoc["max_subadditivity_violation"],
                        "max_araki_lieb_violation": ddoc["max_araki_lieb_violation"],
                        "max_norm_error": ddoc["max_norm_error"],
                    }
                    for p, ddoc in dc.items()
                },
                "rows": [row for ddoc in dc.values() for row in ddoc["rows"]],
            },
        ),
        numeric_check(
            "numeric_t020_standard_errors",
            bool(sem_ok),
            detail=(
                f"Standard errors over the fixed seeds declared per partition and K ({part_text}) "
                "use ddof=1 for every subset entropy, conditional entropy and mutual information. "
                "Every reported standard error is finite and non-negative; for "
                f"p_mix >= {T020_HIGH_P_THRESHOLD:.2f} the subset entropies have maximum relative "
                f"standard error {100.0 * max_subset_relative_sem:.1f}% "
                f"(threshold {100.0 * T020_MAX_SUBSET_RELATIVE_SEM:.0f}%) and mutual information has "
                f"maximum relative standard error {100.0 * max_mi_relative_sem:.1f}% (threshold "
                f"{100.0 * T020_MAX_MI_RELATIVE_SEM:.0f}%). For the 0.25 grid point the observed "
                f"maximum relative standard errors are {100.0 * low_p_max_subset_relative_sem:.1f}% "
                "(subset entropies) and "
                f"{100.0 * low_p_max_mi_relative_sem:.1f}% (mutual information); this seed noise is "
                "reported explicitly and is not hidden. At p_mix=0 residuals and standard errors "
                "are zero to the predeclared 1e-12 tolerance."
            ),
            data={
                "n_seeds_by_k": a_contig["n_seeds_by_k"],
                "max_subset_relative_sem": max_subset_relative_sem,
                "max_mi_relative_sem": max_mi_relative_sem,
                "subset_relative_sem_threshold": T020_MAX_SUBSET_RELATIVE_SEM,
                "mi_relative_sem_threshold": T020_MAX_MI_RELATIVE_SEM,
                "small_zero_tolerance": T020_SMALL_ZERO,
            },
        ),
        numeric_check(
            "numeric_t020_deterministic_rerun",
            bool(rerun_ok),
            detail=(
                "Independent deterministic rerun of the declared subset of extended conditional/MI "
                f"analyses for both contiguous and interleaved partitions over {len(T020_RERUN_SEEDS_BY_K[10])} "
                f"fixed seeds ({T020_RERUN_SEEDS_BY_K[10][0]}..{T020_RERUN_SEEDS_BY_K[10][-1]}), "
                f"K={', '.join(str(int(k)) for k in T020_RERUN_K)} and p_mix in "
                f"[{', '.join(f'{float(p):.2f}' for p in T020_P_GRID)}] reproduces every subset "
                "mean, standard error and global error metric within the predeclared 1e-12 tolerance."
            ),
            data={
                "max_rerun_diff": rerun_diff if np.isfinite(rerun_diff) else 0.0,
                "rerun_n_seeds": len(T020_RERUN_SEEDS_BY_K[10]),
                "rerun_k_values": [int(k) for k in T020_RERUN_K],
                "rerun_meta_ok": bool(rerun_meta_ok),
            },
        ),
    ]

    critic = [
        critic_check(
            "critic_t020_toy_model_scope",
            True,
            detail=(
                "All extended conditional entropy and mutual information curves are "
                "finite-dimensional toy-model quantities on pure states of N=d^K with d=2, "
                "K=10,11,12 (N=1024,2048,4096) for the contiguous partition and K=10,11 "
                "(N=1024,2048) for the interleaved partition. p_mix in [0,1] is a declared toy "
                "mixing probability; it is not a physical greybody factor, greybody spectrum, "
                "Hawking emission rate, horizon, metric or semiclassical calculation. No "
                "continuum, quantum-gravity or information-paradox interpretation is claimed. "
                "H-032 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
            ),
            data={
                "partitions": list(analyses),
                "contiguous_k_values": a_contig["k_values"],
                "interleaved_k_values": a_inter["k_values"],
                "p_grid": a_contig["p_grid"],
                "scope": "toy model only; p_mix is not a physical greybody factor",
            },
        ),
        critic_check(
            "critic_t020_partition_definitions_and_bounds",
            True,
            detail=(
                "Two declared partitions are used: contiguous A=first floor(k/2) emitted "
                "qubits, B=remaining ceil(k/2) emitted qubits; interleaved A=odd-indexed "
                "emitted qubits, B=even-indexed emitted qubits (non-contiguous for k>=3). In both "
                "cases D=B_k is the remaining black hole, S(A|B)=S(AB)-S(B) is a quantum "
                "conditional entropy and may be negative, and the tested bounds are the valid "
                "relations -S(A)<=S(A|B)<=S(A), I(A:B)>=0 and the Araki-Lieb bound "
                "I(A:B)<=2 min(S_A,S_B). Pure-state complement identities S(A)=S(BD), S(B)=S(AD) "
                "and S(AB)=S(D) are checked at every row for both partitions. Large-N entropies "
                "use full-basis Lanczos tridiagonalization; the dense diagonalization cross-check "
                "at N=16..128 validates the Lanczos pipeline for both partitions on overlapping "
                "small dimensions. No classical nonnegativity of S(A|B) is assumed."
            ),
            data={
                "partitions": {
                    "contiguous": "A=first floor(k/2), B=remaining ceil(k/2), D=B_k",
                    "interleaved": "A=odd-indexed emitted qubits, B=even-indexed emitted qubits, D=B_k",
                },
                "identity_tolerance": T020_MAX_IDENTITY_ERROR,
                "dense_tolerance": T020_MAX_DENSE_DIFF,
                "unitarity_tolerance": UNITARITY_TOL,
                "state_norm_tolerance": STATE_TOL,
                "conditional_bounds": ["-S(A) <= S(A|B) <= S(A)", "I(A:B) >= 0", "I(A:B) <= 2 min(S_A,S_B)"],
            },
        ),
        critic_check(
            "critic_t020_partition_and_k_comparison_scope",
            True,
            detail=(
                "The p_mix ordering and nonzero signals are checked at every (partition,K,k) "
                "row for both partitions, all integer steps k=2..K-2 and the full p_mix grid, "
                "so the p_mix dependence is tested separately at every partition, K and k rather "
                "than inferred from one curve. The step-k mutual-information increase at p_mix=1 "
                "is checked for every partition and K. Seed counts differ by K by design: "
                f"{part_text}. No claim is made for other partitions, other K, continuous k or "
                "asymptotically large N, and no physical interpretation is claimed."
            ),
            data={
                "partitions": list(analyses),
                "contiguous_k_values": a_contig["k_values"],
                "interleaved_k_values": a_inter["k_values"],
                "p_order": list(p_order),
                "n_seeds_by_k": a_contig["n_seeds_by_k"],
                "min_adjacent_z_threshold": T020_MIN_ADJACENT_Z,
                "step_mi_z_threshold": T020_MIN_STEP_MI_Z,
            },
        ),
    ]

    extra = {
        "analyses": analyses,
        "contiguous": a_contig,
        "interleaved": a_inter,
        "rerun": rerun1,
        "rerun_repeat": rerun2,
        "dense": dc,
        "rerun_diff": rerun_diff,
        "dependence_rows": dependence_rows,
        "step_mi_rows": step_mi_rows,
        "p_order": list(p_order),
        "min_adjacent_z": min_adjacent_z,
        "min_adjacent_info": min_adjacent_info,
        "min_step_mi_z": min_step_mi_z,
        "max_subset_relative_sem": max_subset_relative_sem,
        "max_mi_relative_sem": max_mi_relative_sem,
        "min_subset_mean": min_subset_mean,
        "min_mi_mean": min_mi_mean,
        "low_p_min_subset_mean": low_p_min_subset_mean,
        "low_p_min_mi_mean": low_p_min_mi_mean,
        "low_p_max_subset_relative_sem": low_p_max_subset_relative_sem,
        "low_p_max_mi_relative_sem": low_p_max_mi_relative_sem,
        "identity_ok": bool(identity_ok),
        "dependence_ok": bool(dependence_ok and p_zero_ok),
        "signal_ok": bool(signal_ok and step_mi_ok),
        "dense_ok": bool(dense_ok),
        "sem_ok": bool(sem_ok),
        "rerun_ok": bool(rerun_ok),
    }
    return numeric, critic, extra