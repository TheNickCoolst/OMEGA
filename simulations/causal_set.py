"""T-008: Spectral dimension of Poisson sprinklings of 2D Minkowski diamonds.

A point set in the unit time-extent diamond of 1+1D Minkowski space can be
generated in light-cone coordinates u = t + x, v = t - x, both uniform in
[0, 1]. The diamond has area (t,x-volume) 1/2, so the density is rho = 2N.
The causal order is the strict product order:

    x < y  <=>  t_y - t_x > |x_y - x_x|  <=>  u_y > u_x and v_y > v_x.

Two discrete diffusion definitions are compared on the same sprinkling:

1. ``comparability``: the comparability graph (edge for every causally related
   pair) with its normalised Laplacian.
2. ``hasse``: the cover graph / Hasse diagram (edge only for cover relations,
   i.e. causal pairs with no intermediate element) with its normalised
   Laplacian. This is the order-based link walk.

For either graph, P(sigma) = (1/N) sum_i exp(-sigma mu_i), where mu_i are the
normalised Laplacian eigenvalues in [0, 2], and
d_s(sigma) = -2 d ln P / d ln sigma.

Dense ``eigvalsh`` is used for N <= 1500. For larger N a deterministic
stochastic Lanczos quadrature (deflated by the constant eigenvector, which is
added back exactly) estimates the heat trace; it is validated against dense
eigenvalues at N = 600 for both walks before it is used at N = 2400.

All seeds, sizes and analysis windows are fixed. Parameters are bounded so
the suite finishes well inside the 600 s / 1 GB budget of T-008.
"""
from __future__ import annotations

import time

import numpy as np
from scipy.linalg import eigh_tridiagonal, eigvalsh

from mathematics.numerics import spectral_dimension_from_return_probability

SEEDS = (20261218, 20261219, 20261220)
N_VALUES = (150, 300, 600, 1200, 1500)
N_LANCZOS = 2400
SIGMA_GRID = np.geomspace(0.05, 100.0, 160)
FIT_WINDOWS = ((0.3, 1.0), (0.5, 2.0), (1.0, 3.0), (3.0, 10.0))
TARGET_DS = 2.0
PLATEAU_TOL = 0.2
MIN_PLATEAU_FACTOR = 3.0

LANCZOS_PROBES = 32
LANCZOS_STEPS = 60
LANCZOS_SEED = 20261218
# Boundary guards so last-bit platform differences cannot flip tie-breaks,
# plateau membership or the stable-window threshold.
PEAK_TIE_RTOL = 1e-12
PLATEAU_BAND_EPS = 1e-12
PLATEAU_FACTOR_EPS = 1e-12


def _require_int(value, name: str, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    value = int(value)
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def _as_1d_array(values, name: str, *, allow_empty: bool = False) -> np.ndarray:
    try:
        arr = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a numeric 1D array") from exc
    if arr.ndim != 1:
        raise ValueError(f"{name} must be a 1D array")
    if arr.size == 0 and not allow_empty:
        raise ValueError(f"{name} must not be empty")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _as_square_matrix(values, name: str, *, dtype=float) -> np.ndarray:
    try:
        arr = np.asarray(values, dtype=dtype)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a non-empty square matrix") from exc
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] == 0:
        raise ValueError(f"{name} must be a non-empty square matrix")
    if dtype is float and not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _sigma_grid(sigmas, *, min_points: int = 2) -> np.ndarray:
    sig = _as_1d_array(sigmas, "sigmas")
    if sig.size < min_points:
        raise ValueError(f"at least {min_points} sigma values are required")
    if np.any(sig <= 0):
        raise ValueError("sigmas must be positive")
    if np.any(np.diff(sig) <= 0):
        raise ValueError("sigmas must be strictly increasing")
    return sig


def sprinkle_2d_diamond(N: int, seed: int) -> dict:
    """Poisson sprinkling of N points into the unit 2D Minkowski diamond.

    u = t + x and v = t - x are independent uniform variables on [0, 1].
    The diamond {(t,x): |x| <= min(t, 1-t), 0 <= t <= 1} has area 1/2, so
    rho = N / (1/2) = 2N. Transformed back, t = (u+v)/2, x = (u-v)/2.
    """
    N = _require_int(N, "N", 2)
    seed = _require_int(seed, "seed", 0)
    rng = np.random.default_rng(seed)
    u = rng.random(N)
    v = rng.random(N)
    t = 0.5 * (u + v)
    x = 0.5 * (u - v)
    return {
        "N": N,
        "seed": seed,
        "u": u,
        "v": v,
        "t": t,
        "x": x,
        "volume": 0.5,
        "density": float(2 * N),
    }


def causal_matrix_from_lightcone(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Strict causal order as 2D product order on light-cone coordinates."""
    u = _as_1d_array(u, "u")
    v = _as_1d_array(v, "v")
    if u.shape != v.shape:
        raise ValueError("u and v must have the same length")
    return (u[:, None] < u[None, :]) & (v[:, None] < v[None, :])


def causal_matrix_from_tx(t: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Strict Minkowski causal order: i < j iff t_j - t_i > |x_j - x_i|."""
    t = _as_1d_array(t, "t")
    x = _as_1d_array(x, "x")
    if t.shape != x.shape:
        raise ValueError("t and x must have the same length")
    return (t[None, :] - t[:, None]) > np.abs(x[None, :] - x[:, None])


def comparability_adjacency(C: np.ndarray) -> np.ndarray:
    """Symmetric comparability graph: an edge for every causally related pair."""
    C = _as_square_matrix(C, "causal matrix", dtype=bool)
    A = C | C.T
    np.fill_diagonal(A, False)
    return A.astype(float)


def hasse_adjacency(C: np.ndarray) -> np.ndarray:
    """Symmetric cover graph (Hasse diagram) of the causal order.

    Relation i < j is a cover iff there is no k with i < k < j. The test is
    exact: ``(successors(i) & predecessors(j)) == 0`` using Python bitsets.
    """
    C = _as_square_matrix(C, "causal matrix", dtype=bool)
    N = C.shape[0]
    row_idx = [np.flatnonzero(C[i]) for i in range(N)]
    succ = [0] * N
    for i in range(N):
        mask = 0
        for j in row_idx[i]:
            mask |= 1 << int(j)
        succ[i] = mask
    pred = [0] * N
    for i in range(N):
        bit = 1 << i
        for j in row_idx[i]:
            pred[int(j)] |= bit
    A = np.zeros((N, N), dtype=bool)
    for i in range(N):
        si = succ[i]
        for j in row_idx[i]:
            j = int(j)
            if (si & pred[j]) == 0:
                A[i, j] = True
                A[j, i] = True
    return A.astype(float)


def normalized_laplacian(A: np.ndarray) -> np.ndarray:
    """Normalised Laplacian L = I - D^(-1/2) A D^(-1/2) of an undirected graph."""
    A = _as_square_matrix(A, "adjacency matrix")
    deg = A.sum(axis=1)
    inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1.0)), 0.0)
    L = np.eye(A.shape[0]) - inv_sqrt[:, None] * A * inv_sqrt[None, :]
    return L


def laplacian_eigenvalues(A: np.ndarray) -> np.ndarray:
    """Sorted eigenvalues of the normalised Laplacian, clipped to [0, 2].

    The exact spectrum of a normalised graph Laplacian lies in [0, 2]. A
    violation beyond numerical tolerance raises instead of being hidden.
    """
    L = normalized_laplacian(A)
    ev = eigvalsh(L, driver="evd")
    if ev.min() < -1e-8 or ev.max() > 2.0 + 1e-7:
        raise ValueError(f"normalised Laplacian spectrum outside [0, 2]: [{ev.min()}, {ev.max()}]")
    return np.clip(ev, 0.0, 2.0)


def return_probability(eigenvalues: np.ndarray, sigmas: np.ndarray) -> np.ndarray:
    """P(sigma) = (1/N) sum_i exp(-sigma mu_i)."""
    ev = _as_1d_array(eigenvalues, "eigenvalues")
    sig = _as_1d_array(sigmas, "sigmas")
    if np.any(sig < 0):
        raise ValueError("sigmas must be non-negative")
    return np.exp(-np.outer(sig, ev)).mean(axis=1)


def local_spectral_dimension(eigenvalues: np.ndarray, sigmas: np.ndarray) -> np.ndarray:
    """Local d_s(sigma) = -2 d ln P / d ln sigma on the log-sigma grid."""
    sig = _sigma_grid(sigmas, min_points=2)
    P = return_probability(eigenvalues, sig)
    if not np.all(np.isfinite(P)) or np.any(P <= 0):
        raise ValueError("return probability must be positive and finite")
    return -2.0 * np.gradient(np.log(P), np.log(sig))


def stable_peak_index(values: np.ndarray, tie_rtol: float = PEAK_TIE_RTOL) -> int:
    """Return a deterministic peak index even when the maximum is tied.

    ``np.argmax`` selects the first index of a flat or near-tied maximum, so a
    last-bit difference between two adjacent grid points can move the reported
    peak to another sigma value. Choose the middle index of all entries within
    a small relative tolerance of the maximum instead. A unique maximum is
    returned unchanged.
    """
    try:
        rtol = float(tie_rtol)
    except (TypeError, ValueError) as exc:
        raise ValueError("tie_rtol must be a non-negative finite number") from exc
    if isinstance(tie_rtol, bool) or not np.isfinite(rtol) or rtol < 0:
        raise ValueError("tie_rtol must be a non-negative finite number")
    vals = np.asarray(values, dtype=float).ravel()
    if vals.size == 0:
        raise ValueError("cannot find a peak in an empty array")
    finite = np.isfinite(vals)
    if not np.any(finite):
        raise ValueError("cannot find a peak without finite values")
    max_val = float(np.max(vals[finite]))
    tol = rtol * max(1.0, abs(max_val))
    candidates = np.flatnonzero(finite & (vals >= max_val - tol))
    return int(candidates[candidates.size // 2])


def plateau_metrics(
    ds_curve: np.ndarray,
    sigmas: np.ndarray = SIGMA_GRID,
    target: float = TARGET_DS,
    tol: float = PLATEAU_TOL,
    min_factor: float = MIN_PLATEAU_FACTOR,
) -> dict:
    """Longest contiguous sigma-range where local d_s stays inside target +- tol.

    A stable plateau requires at least ``min_factor`` (default 3) in sigma.
    Grid points are contiguous in the log-sigma grid used for the scan.
    """
    sig = _sigma_grid(sigmas, min_points=1)
    ds = _as_1d_array(ds_curve, "ds_curve")
    if ds.shape != sig.shape:
        raise ValueError("ds_curve and sigmas must have the same length")
    try:
        target_f = float(target)
    except (TypeError, ValueError) as exc:
        raise ValueError("target must be a finite number") from exc
    try:
        tol_f = float(tol)
        min_factor_f = float(min_factor)
    except (TypeError, ValueError) as exc:
        raise ValueError("tol and min_factor must be finite numbers") from exc
    if not all(np.isfinite([target_f, tol_f, min_factor_f])) or tol_f < 0 or min_factor_f <= 0:
        raise ValueError("target, tol and min_factor must be finite; tol >= 0 and min_factor > 0")
    band_eps = PLATEAU_BAND_EPS * max(1.0, abs(tol_f))
    ok = np.abs(ds - target_f) <= tol_f + band_eps
    best_factor = 1.0
    best_points = 1 if np.any(ok) else 0
    i = 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j + 1 < len(ok) and ok[j + 1]:
                j += 1
            factor = float(sig[j] / sig[i]) if j > i else 1.0
            if factor > best_factor:
                best_factor = factor
                best_points = j - i + 1
            i = j + 1
        else:
            i += 1
    factor_eps = PLATEAU_FACTOR_EPS * max(1.0, abs(min_factor_f))
    return {
        "max_factor": best_factor,
        "max_points": best_points,
        "stable_plateau": bool(best_factor >= min_factor_f - factor_eps),
    }


def analyze_eigenvalues(eigenvalues: np.ndarray, sigmas: np.ndarray = SIGMA_GRID) -> dict:
    """Summarise local d_s, peak and fixed-window fits for one graph spectrum."""
    sig = _sigma_grid(sigmas, min_points=2)
    P = return_probability(eigenvalues, sig)
    if not np.all(np.isfinite(P)) or np.any(P <= 0):
        raise ValueError("return probability must be positive and finite")
    ds = -2.0 * np.gradient(np.log(P), np.log(sig))
    peak_idx = stable_peak_index(ds)
    plateau = plateau_metrics(ds, sig)
    fits = {}
    for lo, hi in FIT_WINDOWS:
        fit = spectral_dimension_from_return_probability(sig, P, lo, hi)
        fits[f"{lo:g}-{hi:g}"] = float(fit["d_s"])
    return {
        "ds_curve": ds,
        "peak_ds": float(ds[peak_idx]),
        "peak_sigma": float(sig[peak_idx]),
        "plateau_factor": float(plateau["max_factor"]),
        "plateau_points": int(plateau["max_points"]),
        "stable_plateau": bool(plateau["stable_plateau"]),
        "fits": fits,
        "fits_spread": float(max(fits.values()) - min(fits.values())),
        "P": P,
    }


def lanczos_heat_trace(
    L: np.ndarray,
    sigmas: np.ndarray = SIGMA_GRID,
    probes: int = LANCZOS_PROBES,
    steps: int = LANCZOS_STEPS,
    seed: int = LANCZOS_SEED,
) -> np.ndarray:
    """Stochastic Lanczos quadrature for P(sigma) = (1/N) Tr exp(-sigma L).

    Deterministic Rademacher probes are projected onto the orthogonal
    complement of the constant vector; the zero-eigenvalue contribution 1/N is
    added back exactly. Full reorthogonalisation keeps the Lanczos
    tridiagonalisation stable. Validated against dense eigenvalues in
    ``run_default_suite``.
    """
    L = _as_square_matrix(L, "Laplacian")
    probes = _require_int(probes, "probes", 1)
    steps = _require_int(steps, "steps", 1)
    seed = _require_int(seed, "seed", 0)
    sig = _sigma_grid(sigmas, min_points=1)
    N = L.shape[0]
    steps = min(steps, N)
    rng = np.random.default_rng(seed)
    approx = np.zeros_like(sig)
    Q = np.empty((steps, N), dtype=float)
    for _ in range(probes):
        z = rng.choice([-1.0, 1.0], size=N)
        z = z - z.mean()
        n2 = float(z @ z)
        if n2 <= 0:
            continue
        q = z / np.sqrt(n2)
        alphas = np.empty(steps, dtype=float)
        betas = np.empty(steps - 1, dtype=float)
        beta_prev = 0.0
        for j in range(steps):
            Q[j] = q
            w = L @ q
            if j > 0:
                w -= beta_prev * Q[j - 1]
            alpha = float(q @ w)
            w -= alpha * q
            # Full reorthogonalisation against the current Krylov basis.
            w -= Q[: j + 1].T @ (Q[: j + 1] @ w)
            beta = float(np.linalg.norm(w))
            alphas[j] = alpha
            if j < steps - 1:
                betas[j] = beta
                beta_prev = beta
                q = w / beta if beta > 1e-12 else np.zeros(N)
        theta, V = eigh_tridiagonal(alphas, betas)
        weights = V[0, :] ** 2
        approx += (n2 / N) * (np.exp(-np.outer(sig, theta)) @ weights)
    return approx / probes + 1.0 / N


def _er_matched_adjacency(reference_adjacency: np.ndarray, seed: int) -> np.ndarray:
    """Erdos-Renyi graph with the same N and mean degree as the reference graph."""
    A = _as_square_matrix(reference_adjacency, "adjacency matrix")
    N = A.shape[0]
    if N < 2:
        raise ValueError("adjacency matrix must contain at least 2 nodes")
    if np.any(A < 0):
        raise ValueError("adjacency matrix must be non-negative")
    seed = _require_int(seed, "seed", 0)
    mean_degree = float(A.sum(axis=1).mean())
    p = min(1.0, mean_degree / (N - 1))
    rng = np.random.default_rng(seed)
    upper = rng.random((N, N)) < p
    upper = np.triu(upper, 1)
    return (upper | upper.T).astype(float)


def run_default_suite() -> dict:
    """Bounded deterministic T-008 simulation suite.

    Finite-size scaling over N in {150, 300, 600, 1200, 1500} x 3 seeds for
    both walks, negative controls at N=600 (shuffled-time labels and
    degree-matched Erdos-Renyi graphs), and a validated Lanczos extension at
    N=2400. Returns raw summary values; all rounding for stored evidence is
    done by the experiment runner.
    """
    start = time.perf_counter()
    scaling: dict[str, dict] = {}
    structure = {
        "causal_order_matches_minkowski": True,
        "hasse_is_subset_of_comparability": True,
        "max_zero_eigenvalue_multiplicity": 1,
        "diamond_volume": 0.5,
    }

    def _summary_only(summary: dict) -> dict:
        return {k: v for k, v in summary.items() if k not in ("ds_curve", "P")}

    for N in N_VALUES:
        per_seed = {"comp": [], "hasse": []}
        edges_comp = []
        edges_hasse = []
        gaps_comp = []
        gaps_hasse = []
        for seed in SEEDS:
            sp = sprinkle_2d_diamond(N, seed)
            C = causal_matrix_from_lightcone(sp["u"], sp["v"])
            C_tx = causal_matrix_from_tx(sp["t"], sp["x"])
            if not np.array_equal(C, C_tx):
                structure["causal_order_matches_minkowski"] = False
            A_comp = comparability_adjacency(C)
            A_hasse = hasse_adjacency(C)
            if not np.all(A_hasse <= A_comp):
                structure["hasse_is_subset_of_comparability"] = False
            ev_comp = laplacian_eigenvalues(A_comp)
            ev_hasse = laplacian_eigenvalues(A_hasse)
            if np.sum(ev_comp < 1e-10) != 1 or np.sum(ev_hasse < 1e-10) != 1:
                structure["max_zero_eigenvalue_multiplicity"] = max(
                    structure["max_zero_eigenvalue_multiplicity"],
                    int(max(np.sum(ev_comp < 1e-10), np.sum(ev_hasse < 1e-10))),
                )
            per_seed["comp"].append(_summary_only(analyze_eigenvalues(ev_comp)))
            per_seed["hasse"].append(_summary_only(analyze_eigenvalues(ev_hasse)))
            edges_comp.append(int(round(A_comp.sum() / 2)))
            edges_hasse.append(int(round(A_hasse.sum() / 2)))
            gaps_comp.append(float(ev_comp[1]))
            gaps_hasse.append(float(ev_hasse[1]))
        scaling[str(N)] = {
            "N": N,
            "seeds": list(SEEDS),
            "comp": per_seed["comp"],
            "hasse": per_seed["hasse"],
            "edges_comp_mean": float(np.mean(edges_comp)),
            "edges_hasse_mean": float(np.mean(edges_hasse)),
            "spectral_gap_comp_mean": float(np.mean(gaps_comp)),
            "spectral_gap_hasse_mean": float(np.mean(gaps_hasse)),
        }

    # Negative controls at N=600, seed 20261218.
    N_ctrl = 600
    seed_ctrl = SEEDS[0]
    sp = sprinkle_2d_diamond(N_ctrl, seed_ctrl)
    C = causal_matrix_from_lightcone(sp["u"], sp["v"])
    A_comp = comparability_adjacency(C)
    A_hasse = hasse_adjacency(C)
    base_comp = analyze_eigenvalues(laplacian_eigenvalues(A_comp))
    base_hasse = analyze_eigenvalues(laplacian_eigenvalues(A_hasse))
    # Control 1: shuffle the time labels relative to the spatial positions.
    rng_shuffle = np.random.default_rng(seed_ctrl + 101)
    t_shuffled = rng_shuffle.permutation(sp["t"])
    C_shuffled = causal_matrix_from_tx(t_shuffled, sp["x"])
    A_sh_comp = comparability_adjacency(C_shuffled)
    A_sh_hasse = hasse_adjacency(C_shuffled)
    sh_comp = analyze_eigenvalues(laplacian_eigenvalues(A_sh_comp))
    sh_hasse = analyze_eigenvalues(laplacian_eigenvalues(A_sh_hasse))
    # Control 2: degree-matched Erdos-Renyi graphs (no causal order).
    er_comp = analyze_eigenvalues(laplacian_eigenvalues(_er_matched_adjacency(A_comp, seed_ctrl + 7)))
    er_hasse = analyze_eigenvalues(laplacian_eigenvalues(_er_matched_adjacency(A_hasse, seed_ctrl + 8)))

    def _diff(a: dict, b: dict) -> dict:
        delta = a["ds_curve"] - b["ds_curve"]
        return {
            "max_abs_curve_diff": float(np.max(np.abs(delta))),
            "rms_curve_diff": float(np.sqrt(np.mean(delta**2))),
            "peak_diff": float(a["peak_ds"] - b["peak_ds"]),
        }

    controls = {
        "N": N_ctrl,
        "seed": seed_ctrl,
        "base": {"comp": base_comp, "hasse": base_hasse},
        "shuffled_time": {
            "comp": sh_comp,
            "hasse": sh_hasse,
            "diff_vs_base": {"comp": _diff(sh_comp, base_comp), "hasse": _diff(sh_hasse, base_hasse)},
        },
        "er_matched": {
            "comp": er_comp,
            "hasse": er_hasse,
            "diff_vs_base": {"comp": _diff(er_comp, base_comp), "hasse": _diff(er_hasse, base_hasse)},
        },
    }

    # Lanczos validation at N=600 against dense eigenvalues for both walks.
    validation_walks = {}
    for walk, base, adjacency in (
        ("comp", base_comp, A_comp),
        ("hasse", base_hasse, A_hasse),
    ):
        L_val = normalized_laplacian(adjacency)
        P_slq = lanczos_heat_trace(L_val, SIGMA_GRID)
        ds_slq = -2.0 * np.gradient(np.log(P_slq), np.log(SIGMA_GRID))
        mask = (SIGMA_GRID >= 0.3) & (SIGMA_GRID <= 10.0)
        rel_p = np.abs(P_slq[mask] - base["P"][mask]) / base["P"][mask]
        validation_walks[walk] = {
            "peak_exact": float(base["peak_ds"]),
            "peak_lanczos": float(np.max(ds_slq)),
            "rel_p_mean": float(np.mean(rel_p)),
            "rel_p_max": float(np.max(rel_p)),
        }
    lanczos = {
        "probes": LANCZOS_PROBES,
        "steps": LANCZOS_STEPS,
        "seed": LANCZOS_SEED,
        "validation": {
            "N": N_ctrl,
            "seed": seed_ctrl,
            "walks": validation_walks,
        },
    }
    # Larger-N Lanczos extension at N=2400, seed 20261218.
    sp_large = sprinkle_2d_diamond(N_LANCZOS, seed_ctrl)
    C_large = causal_matrix_from_lightcone(sp_large["u"], sp_large["v"])
    large = {"N": N_LANCZOS, "seed": seed_ctrl}
    for walk, adjacency in (
        ("comp", comparability_adjacency(C_large)),
        ("hasse", hasse_adjacency(C_large)),
    ):
        L_large = normalized_laplacian(adjacency)
        P_large = lanczos_heat_trace(L_large, SIGMA_GRID)
        ds_large = -2.0 * np.gradient(np.log(P_large), np.log(SIGMA_GRID))
        peak_idx = stable_peak_index(ds_large)
        plat = plateau_metrics(ds_large, SIGMA_GRID)
        large[walk] = {
            "peak_ds": float(ds_large[peak_idx]),
            "peak_sigma": float(SIGMA_GRID[peak_idx]),
            "plateau_factor": float(plat["max_factor"]),
            "stable_plateau": bool(plat["stable_plateau"]),
        }
    lanczos["large_N"] = large

    return {
        "parameters": {
            "N_values": list(N_VALUES),
            "seeds": list(SEEDS),
            "sigma_min": float(SIGMA_GRID[0]),
            "sigma_max": float(SIGMA_GRID[-1]),
            "sigma_points": int(len(SIGMA_GRID)),
            "fit_windows": [list(w) for w in FIT_WINDOWS],
            "plateau_band": [TARGET_DS - PLATEAU_TOL, TARGET_DS + PLATEAU_TOL],
            "plateau_min_factor": MIN_PLATEAU_FACTOR,
            "lanczos_large_N": N_LANCZOS,
        },
        "structure": structure,
        "scaling": scaling,
        "controls": controls,
        "lanczos": lanczos,
        "runtime_seconds": time.perf_counter() - start,
    }
