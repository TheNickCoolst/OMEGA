"""Spectral dimension of discrete geometries via heat-kernel return probability.

For a graph with normalised Laplacian eigenvalues mu_i in [0, 2] (continuous
time random walk), the return probability is

    P(sigma) = (1/N) sum_i exp(-sigma mu_i)

and the spectral dimension is d_s = -2 d ln P / d ln sigma on an intermediate
window. For a d-dimensional periodic lattice mu_k = (2/d) sum_j (1 - cos k_j)
and d_s -> d. The estimator is exact up to finite-size effects.

Simulation parameters are bounded: lattices up to L=32 in d=4 and graphs up to
N=1400 are small enough for free CI runners and finish in seconds.
"""
from __future__ import annotations

import numpy as np

from mathematics.numerics import spectral_dimension_from_return_probability

# Boundary guard so last-bit platform differences cannot flip boolean flags.
THRESHOLD_EPS = 1e-12


def _require_int(value, name: str, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    value = int(value)
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def _finite_float(value, name: str, *, positive: bool = False) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if isinstance(value, bool) or not np.isfinite(num):
        raise ValueError(f"{name} must be a finite number")
    if positive and num <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return num


def _as_1d_finite(values, name: str) -> np.ndarray:
    try:
        arr = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a numeric 1D array") from exc
    if arr.ndim != 1:
        raise ValueError(f"{name} must be a 1D array")
    if arr.size == 0:
        raise ValueError(f"{name} must not be empty")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _as_square_finite(values, name: str) -> np.ndarray:
    try:
        arr = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a non-empty square matrix") from exc
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] == 0:
        raise ValueError(f"{name} must be a non-empty square matrix")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def lattice_eigenvalues(d: int, L: int) -> np.ndarray:
    d = _require_int(d, "d", 1)
    L = _require_int(L, "L", 2)
    lam = np.zeros([L] * d, dtype=float)
    for axis in range(d):
        k = np.arange(L)
        shape = [1] * d
        shape[axis] = L
        lam = lam + (1.0 - np.cos(2.0 * np.pi * k / L)).reshape(shape)
    # normalised graph Laplacian: mu = 2 * (1/d) sum (1 - cos)
    return 2.0 * lam / d


def return_probability_from_eigenvalues(eigenvalues: np.ndarray, sigmas: np.ndarray) -> np.ndarray:
    try:
        ev = np.asarray(eigenvalues, dtype=float).ravel()
    except (TypeError, ValueError) as exc:
        raise ValueError("eigenvalues must be a numeric array") from exc
    ev = _as_1d_finite(ev, "eigenvalues")
    sig = _as_1d_finite(sigmas, "sigmas")
    if np.any(sig < 0):
        raise ValueError("sigmas must be non-negative")
    return np.array([float(np.mean(np.exp(-s * ev))) for s in sig])


def lattice_spectral_dimension(d: int, L: int, sigma_min: float = 10.0, upper_divisor: float = 25.0, n_sigmas: int = 80) -> dict:
    d = _require_int(d, "d", 1)
    L = _require_int(L, "L", 2)
    sigma_min = _finite_float(sigma_min, "sigma_min", positive=True)
    upper_divisor = _finite_float(upper_divisor, "upper_divisor", positive=True)
    n_sigmas = _require_int(n_sigmas, "n_sigmas", 2)
    sigma_max = max(L * L / upper_divisor, sigma_min * 2.0)
    sigmas = np.geomspace(max(0.1, sigma_min / 4.0), sigma_max, n_sigmas)
    ev = lattice_eigenvalues(d, L)
    P = return_probability_from_eigenvalues(ev, sigmas)
    fit = spectral_dimension_from_return_probability(sigmas, P, sigma_min, sigma_max)
    fit.update({
        "d": d,
        "L": L,
        "N": int(L**d),
        "window": [sigma_min, sigma_max],
        "relative_deviation_from_d": (fit["d_s"] - d) / d,
    })
    return fit


def normalized_laplacian_eigenvalues(adjacency: np.ndarray) -> np.ndarray:
    A = _as_square_finite(adjacency, "adjacency matrix")
    deg = A.sum(axis=1)
    inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1.0)), 0.0)
    D = np.diag(inv_sqrt)
    L = np.eye(A.shape[0]) - D @ A @ D
    return np.linalg.eigvalsh(L)


def er_graph_control(N: int = 1200, mean_degree: float = 10.0, seed: int = 20261218) -> dict:
    """Erdos-Renyi random graph: non-geometric negative control."""
    N = _require_int(N, "N", 2)
    mean_degree = _finite_float(mean_degree, "mean_degree")
    if mean_degree < 0 or mean_degree > N - 1:
        raise ValueError("mean_degree must be between 0 and N - 1")
    seed = _require_int(seed, "seed", 0)
    rng = np.random.default_rng(seed)
    p = mean_degree / (N - 1)
    upper = rng.random((N, N)) < p
    upper = np.triu(upper, 1)
    A = (upper | upper.T).astype(float)
    ev = normalized_laplacian_eigenvalues(A)
    sigmas = np.geomspace(0.1, 40.0, 80)
    P = return_probability_from_eigenvalues(ev, sigmas)
    windows = [(0.3, 1.0), (1.0, 3.0), (3.0, 10.0), (10.0, 30.0)]
    fits = []
    for lo, hi in windows:
        f = spectral_dimension_from_return_probability(sigmas, P, lo, hi)
        f["window"] = [lo, hi]
        fits.append(f)
    d_values = [f["d_s"] for f in fits]
    return {
        "N": N,
        "mean_degree_target": mean_degree,
        "mean_degree_realized": float(A.sum(axis=1).mean()),
        "seed": seed,
        "fits": fits,
        "d_s_values": d_values,
        "window_spread": float(max(d_values) - min(d_values)),
        "stable_finite_dimension": bool(max(d_values) - min(d_values) < 0.25 - THRESHOLD_EPS),
        "spectral_gap": float(ev[1]) if len(ev) > 1 else 0.0,
        "smallest_eigenvalues": [float(v) for v in ev[:5]],
    }


def lattice_convergence(d: int, L_values: list[int], sigma_min: float = 10.0, upper_divisor: float = 25.0) -> dict:
    d = _require_int(d, "d", 1)
    if not isinstance(L_values, (list, tuple)) or not L_values:
        raise ValueError("L_values must be a non-empty list of integers")
    L_values = [_require_int(L, "L", 2) for L in L_values]
    results = [lattice_spectral_dimension(d, L, sigma_min=sigma_min, upper_divisor=upper_divisor) for L in L_values]
    d_s = [r["d_s"] for r in results]
    monotone_toward_d = (
        all(abs(b - d) <= abs(a - d) + 1e-9 - THRESHOLD_EPS for a, b in zip(d_s, d_s[1:]))
        if len(d_s) > 1
        else True
    )
    return {
        "d": d,
        "L_values": L_values,
        "results": results,
        "deviations": [r["relative_deviation_from_d"] for r in results],
        "monotone_toward_d": bool(monotone_toward_d),
    }


def run_default_suite() -> dict:
    """Bounded default simulation suite (seconds on a free CPU runner)."""
    suite = {
        "lattices": {
            "2": lattice_spectral_dimension(2, 128),
            "3": lattice_spectral_dimension(3, 48),
            "4": lattice_spectral_dimension(4, 28),
        },
        "convergence_d4": lattice_convergence(4, [20, 24, 28]),
        "convergence_d3": lattice_convergence(3, [24, 32, 48]),
        "er_control": er_graph_control(),
        "estimator": "d_s = -2 d ln P(sigma) / d ln sigma, P(sigma) = mean_i exp(-sigma mu_i)",
        "note": "Toy discrete geometries. Lattice results validate the estimator; they are not evidence for a specific quantum gravity model.",
    }
    return suite


if __name__ == "__main__":
    import json

    print(json.dumps(run_default_suite(), indent=2))
