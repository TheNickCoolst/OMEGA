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

    peaks = [int(np.argmax(c)) for c in curves]
    page_k = n_qubits // 2 if n_qubits % 2 == 0 else None
    dims_b = runs[0]["dims_black_hole"]
    dims_r = runs[0]["dims_radiation"]
    page_dim_b = dims_b[page_k] if page_k is not None else None
    page_dim_r = dims_r[page_k] if page_k is not None else None

    rises = [
        all(c[i] <= c[i + 1] + 1e-12 for i in range(int(np.argmax(c))))
        for c in curves
    ]
    falls = [
        all(c[i] >= c[i + 1] - 1e-12 for i in range(int(np.argmax(c)), n_qubits))
        for c in curves
    ]
    turnovers = [
        bool(0 < p < n_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
        for p, c in zip(peaks, curves)
    ]
    ideal_bound = [min(k, n_qubits - k) * float(np.log(d)) for k in k_values]
    peak_idx_mean = int(np.argmax(mean))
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
        "peak_relative_sem": (peak_sem / peak_mean) if peak_mean > 0 else None,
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
                f"to {a['final_mean_entropy']:.2e} at k={a['n_qubits']}; all {a['turnover_seed_count']}/{a['n_seeds']} "
                f"seeds have their maximum at k={a['page_k']} and turn over, with monotone rise before and "
                "monotone fall after the peak."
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
                f"Every seed and step satisfies 0 <= S_R(k) <= min(k,K-k) ln {a['d']} within tolerance: maximum "
                f"bound violation {a['max_schmidt_bound_violation']:.2e}; dense eigenvalue and SVD Schmidt "
                f"entropies agree within {a['max_schmidt_entropy_error']:.2e}."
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
                f"Across {a['n_seeds'] * a['n_qubits']} Haar-random unitaries, max ||U_k^dag U_k - I|| = "
                f"{a['max_unitarity_error']:.2e} and max ||G_k^dag G_k - I|| = {a['max_global_unitarity_error']:.2e} "
                f"for G_k = U_k (x) I_R; maximum state-norm deviation {a['max_norm_error']:.2e}."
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
                f"Global pure-state density matrix rho_tot = |psi><psi| stays normalized: maximum "
                f"|Tr(rho_tot^2) - 1| = {a['max_purity_error']:.2e} (abort threshold {PURITY_TOL:.0e}) and "
                f"maximum |Tr(rho_tot) - 1| = {a['max_total_trace_error']:.2e}."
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
                f"Reduced states rho_R and rho_B are Hermitian (max residual {a['max_hermiticity_error']:.2e}), "
                f"trace-normalized (max error {a['max_reduced_trace_error']:.2e}), positive within tolerance "
                f"(minimum eigenvalue {a['min_eigenvalue']:.2e}), and satisfy max |S_R - S_B| = "
                f"{a['max_entropy_complement_error']:.2e} at every step."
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
        z_score = residual / central_sem if central_sem > 0 else None
        peaks = [int(np.argmax(c)) for c in curves]
        turnovers = [
            bool(0 < p < k_qubits and c[p] > c[0] + 0.1 and c[p] > c[-1] + 0.1 and abs(c[-1]) <= ENTROPY_TOL)
            for p, c in zip(peaks, curves)
        ]
        rises = [
            all(c[i] <= c[i + 1] + 1e-12 for i in range(int(np.argmax(c))))
            for c in curves
        ]
        falls = [
            all(c[i] >= c[i + 1] - 1e-12 for i in range(int(np.argmax(c)), k_qubits))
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
            "central_relative_sem": central_sem / central_mean if central_mean > 0 else None,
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
    peaks = [int(np.argmax(c)) for c in curves]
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
        "final_relative_sem": float(sem[-1] / mean[-1]) if mean[-1] > 0 else None,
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
                f"the peak, and ends at entropy <= {s['max_final_entropy']:.2e}; maximum Schmidt-bound violation "
                f"{s['max_schmidt_bound_violation']:.2e}."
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
                f"{s['even_abs_residuals']} (decreasing={s['even_residual_decreasing']}) and along odd K "
                f"{s['odd_abs_residuals']} (decreasing={s['odd_residual_decreasing']}); maximum "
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
                f"curves and central deficits (max differences {max_rerun_mean_diff:.2e}, "
                f"{max_rerun_deficit_diff:.2e}) and the reset-control mean entropy/purity curves "
                f"(max differences {max_rerun_control_entropy_diff:.2e}, {max_rerun_control_purity_diff:.2e}); "
                "threshold 1e-12."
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
                f"Across all sizes and seeds: max ||U^dag U-I||={s['max_unitarity_error']:.2e}, "
                f"max global unitarity error={s['max_global_unitarity_error']:.2e}, max norm error={s['max_norm_error']:.2e}, "
                f"max purity error={s['max_purity_error']:.2e}, max |S_R-S_B|={s['max_entropy_complement_error']:.2e}, "
                f"minimum eigenvalue={s['min_eigenvalue']:.2e}."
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
                f"mean entropy curve {c['mean_curve']} is monotone non-decreasing for all seeds "
                f"({c['all_monotone_nondecreasing']}), turnover seeds={c['turnover_seed_count']}/{c['n_seeds']}, "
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
                f"(threshold > 0.5). Individual Haar unitaries remain unitary to {c['max_unitarity_error']:.2e}, "
                "so the purity loss comes from the non-unitary reset."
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
                "relative_sem": (sem / mean) if mean > 0 else None,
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
                "relative_sem": (sem / mean) if mean > 0 else None,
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
        f"(maximally mixed {row['maximally_mixed_purity_a']:.4f}), control I={row['ctrl_i_ab']['mean']:.2e}, "
        f"control |I|max={row['ctrl_i_abs_max']:.2e}"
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
                + f". Maximum purity identity error {u['max_purity_identity_error']:.2e} and purity-bound violation "
                f"{u['max_purity_bound_violation']:.2e}."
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
                f"Exact identities checked with dense reduced density matrices: maximum |S_A - S_complement(A)| and "
                f"|S_B - S_complement(B)| = {u['max_complement_error']:.2e} (threshold {SUBSYS_MAX_IDENTITY_ERROR}); "
                f"maximum subadditivity violation of I(A:B) = {u['max_subadditivity_violation']:.2e}; maximum Araki-Lieb "
                f"violation I(A:B) <= 2 min(S_A,S_B) = {u['max_araki_lieb_violation']:.2e}; maximum difference between the "
                f"S_AB from the subsystem routine and the dense radiation entropy of simulate_seed = {dense_model_error:.2e} "
                f"(and {scan_dense_model_error:.2e} in the K=4..7 scan); maximum complement-identity error in the scan = "
                f"{sc['max_complement_error']:.2e}. Cross-check against simulate_reset_control: {dense_control_error:.2e} "
                f"and {scan_dense_control_error:.2e}."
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
                f"(I(A:B), S_A, S_B, S_AB, purity(A), purity(B)) and control means to maximum difference "
                f"{max_rerun_diff:.2e} (threshold 1e-12)."
            ),
            data={"max_rerun_diff": max_rerun_diff},
        ),
        numeric_check(
            "numeric_control_zero_mutual_information",
            bool(control_zero_ok),
            detail=(
                "Product/reset control at the same seeds and steps: maximum |I(A:B)| across all seeds and steps is "
                f"{max(row['ctrl_i_abs_max'] for row in u['rows']):.2e} (threshold {SUBSYS_MAX_ABS_I_CONTROL}) and "
                f"{sc['max_ctrl_i_abs']:.2e} in the K=4..7 scan; maximum purity-factorization error "
                f"{u['max_ctrl_purity_factorization_error']:.2e}; maximum entropy-additivity error "
                f"{u['max_ctrl_entropy_additivity_error']:.2e}; dense cross-check against simulate_reset_control "
                f"{dense_control_error:.2e} and {scan_dense_control_error:.2e}."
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
                    f"{row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} vs control {row['ctrl_i_ab']['mean']:.2e}"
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

