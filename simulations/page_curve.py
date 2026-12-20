"""T-012: Toy Page curve from random-unitary black-hole evaporation.

Finite-dimensional toy model
----------------------------
A toy black hole starts in a pure state on a Hilbert space B_0 of dimension
N = d**K (N = 64, d = 2, K = 6). Radiation starts empty. At each step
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
dim B_k = dim R_k = sqrt(N) = 8 for N = 64. All entropies are computed by
exact dense diagonalization of the reduced density matrices (Schmidt spectra)
for N <= 64; no Lanczos approximation is needed at this size.

Scope: this is a toy model of unitary emission. It has no metric, horizon,
temperature, greybody factors or semiclassical Hawking calculation. It does
not resolve the black-hole information paradox and makes no quantum-gravity
claim. H-017 records the toy-model statement; H-018 (physical relevance) and
H-008 remain HYPOTHESIS.
"""
from __future__ import annotations

import time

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
