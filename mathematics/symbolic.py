"""Exact symbolic and high-precision numeric checks with SymPy and mpmath."""
from __future__ import annotations

import math
from typing import Callable, Iterable

import mpmath as mp
import sympy as sp


def simplify_expr(expr) -> sp.Expr:
    expr = sp.sympify(expr)
    out = sp.cancel(sp.together(sp.expand(expr)))
    if out == 0:
        return sp.Integer(0)
    out = sp.simplify(out)
    if out == 0:
        return sp.Integer(0)
    out = sp.trigsimp(out)
    return sp.simplify(out)


def is_zero(expr) -> bool:
    """Decide whether an expression is identically zero by exact simplification."""
    return simplify_expr(expr) == 0


def residual(lhs, rhs) -> sp.Expr:
    return simplify_expr(sp.sympify(lhs) - sp.sympify(rhs))


def numeric_abs(expr, subs: dict, dps: int = 50) -> float:
    """Evaluate |expr| with mpmath at high precision."""
    expr = sp.sympify(expr)
    symbols = list(subs.keys())
    fn = sp.lambdify(symbols, expr, modules="mpmath")
    with mp.workdps(dps):
        vals = [mp.mpf(str(subs[s])) for s in symbols]
        val = fn(*vals)
        return float(abs(mp.mpf(val)))


def eval_mp(expr, subs: dict, dps: int = 50) -> mp.mpf:
    expr = sp.sympify(expr)
    symbols = list(subs.keys())
    fn = sp.lambdify(symbols, expr, modules="mpmath")
    with mp.workdps(dps):
        vals = [mp.mpf(str(subs[s])) for s in symbols]
        return mp.mpf(fn(*vals))


def random_residual_check(
    expr,
    symbol_names: list[str],
    sampler: Callable[[int, "object"], list[dict]],
    n: int = 8,
    seed: int = 0,
    tolerance: float = 1e-40,
    dps: int = 60,
) -> dict:
    """Evaluate a residual at deterministic sample points.

    The sampler receives (n, rng) and returns a list of substitution dicts.
    """
    import random

    rng = random.Random(seed)
    points = sampler(n, rng)
    residuals = []
    for pt in points:
        residuals.append(numeric_abs(expr, {k: pt[k] for k in symbol_names}, dps=dps))
    max_res = max(residuals) if residuals else float("inf")
    return {
        "n_points": len(points),
        "max_abs_residual": max_res,
        "tolerance": tolerance,
        "passed": bool(max_res <= tolerance),
        "seed": seed,
    }


def positive_log_sampler(symbol_names: list[str], lo: float = 0.1, hi: float = 10.0) -> Callable:
    """Return a sampler over positive log-uniform values for the given symbols."""
    import random

    def _sampler(n: int, rng: random.Random) -> list[dict]:
        out = []
        for _ in range(n):
            out.append({name: 10 ** rng.uniform(math.log10(lo), math.log10(hi)) for name in symbol_names})
        return out

    return _sampler


def solve_linear_rational(matrix: list[list], rhs: list) -> list[sp.Rational]:
    """Solve a square rational linear system exactly; raises on singularity."""
    A = sp.Matrix([[sp.Rational(x) for x in row] for row in matrix])
    b = sp.Matrix([sp.Rational(x) for x in rhs])
    if A.det() == 0:
        raise ValueError("singular matrix")
    sol = A.LUsolve(b)
    return [sp.Rational(v) for v in sol]


def rational_zero(expr) -> bool:
    """Check exact vanishing after putting the expression over a common denominator."""
    return sp.cancel(sp.together(sp.sympify(expr))) == 0


def mp_str(value: mp.mpf, digits: int = 12) -> str:
    return mp.nstr(value, digits)


def fmt_sci(value, digits: int = 10) -> str:
    return f"{float(value):.{digits}e}"
