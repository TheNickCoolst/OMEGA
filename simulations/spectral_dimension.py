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


def lattice_eigenvalues(d: int, L: int) -> np.ndarray:
    lam = np.zeros([L] * d, dtype=float)
    for axis in range(d):
        k = np.arange(L)
        shape = [1] * d
        shape[axis] = L
        lam = lam + (1.0 - np.cos(2.0 * np.pi * k / L)).reshape(shape)
    # normalised graph Laplacian: mu = 2 * (1/d) sum (1 - cos)
    return 2.0 * lam / d


def return_probability_from_eigenvalues(eigenvalues: np.ndarray, sigmas: np.ndarray) -> np.ndarray:
    ev = np.asarray(eigenvalues, dtype=float).ravel()
    return np.array([float(np.mean(np.exp(-s * ev))) for s in sigmas])


def lattice_spectral_dimension(d: int, L: int, sigma_min: float = 10.0, upper_divisor: float = 25.0, n_sigmas: int = 80) -> dict:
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
    A = np.asarray(adjacency, dtype=float)
    deg = A.sum(axis=1)
    inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1.0)), 0.0)
    D = np.diag(inv_sqrt)
    L = np.eye(A.shape[0]) - D @ A @ D
    return np.linalg.eigvalsh(L)


def er_graph_control(N: int = 1200, mean_degree: float = 10.0, seed: int = 20261218) -> dict:
    """Erdos-Renyi random graph: non-geometric negative control."""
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
