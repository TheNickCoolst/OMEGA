"""Numerical helpers: integration, convergence, power-law fits, Monte Carlo."""
from __future__ import annotations

import numpy as np
from scipy import integrate


def quad_value(f, a: float, b: float, epsabs: float = 1e-12, epsrel: float = 1e-12) -> dict:
    value, error = integrate.quad(f, a, b, epsabs=epsabs, epsrel=epsrel, limit=200)
    return {"value": float(value), "error_estimate": float(error)}


def power_law_fit(x: np.ndarray, y: np.ndarray, lo: float | None = None, hi: float | None = None) -> dict:
    """Fit log(y) = slope * log(x) + intercept and return slope standard error."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = (x > 0) & (y > 0) & np.isfinite(x) & np.isfinite(y)
    if lo is not None:
        mask &= x >= lo
    if hi is not None:
        mask &= x <= hi
    xs = np.log(x[mask])
    ys = np.log(y[mask])
    n = int(mask.sum())
    if n < 3:
        raise ValueError("not enough points for a power-law fit")
    slope, intercept = np.polyfit(xs, ys, 1)
    pred = slope * xs + intercept
    ss_res = float(np.sum((ys - pred) ** 2))
    ss_tot = float(np.sum((ys - np.mean(ys)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    if n > 2:
        se_slope = float(np.sqrt(ss_res / (n - 2) / np.sum((xs - np.mean(xs)) ** 2)))
    else:
        se_slope = float("nan")
    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "r2": float(r2),
        "slope_stderr": se_slope,
        "n_points": n,
    }


def spectral_dimension_from_return_probability(sigmas, probabilities, lo: float, hi: float) -> dict:
    """d_s = -2 d ln P(sigma) / d ln sigma on a fit window."""
    fit = power_law_fit(np.asarray(sigmas), np.asarray(probabilities), lo=lo, hi=hi)
    fit["d_s"] = -2.0 * fit["slope"]
    fit["d_s_stderr"] = 2.0 * fit["slope_stderr"]
    return fit


def monte_carlo_mean(samples: np.ndarray, conf: float = 0.95) -> dict:
    samples = np.asarray(samples, dtype=float)
    n = len(samples)
    mean = float(np.mean(samples))
    sem = float(np.std(samples, ddof=1) / np.sqrt(n)) if n > 1 else float("nan")
    # normal quantile for 95% is 1.959963984540054
    z = {0.68: 1.0, 0.90: 1.6448536269514722, 0.95: 1.959963984540054, 0.99: 2.5758293035489004}.get(conf, 1.959963984540054)
    return {
        "n": n,
        "mean": mean,
        "sem": sem,
        "ci_low": mean - z * sem,
        "ci_high": mean + z * sem,
        "confidence": conf,
    }


def convergence_ratio(values: list[float]) -> dict:
    """Given successive refinement results, report monotone convergence and spread."""
    vals = np.asarray(values, dtype=float)
    diffs = np.abs(np.diff(vals))
    return {
        "values": [float(v) for v in vals],
        "successive_differences": [float(d) for d in diffs],
        "decreasing_differences": bool(len(diffs) < 2 or np.all(np.diff(diffs) <= 0)),
        "spread": float(vals.max() - vals.min()),
    }
