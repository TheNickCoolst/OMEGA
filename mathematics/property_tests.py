"""Deterministic property checks for the mathematical core."""
from __future__ import annotations

import random
from fractions import Fraction

import sympy as sp

from .dimensions import Dim, apply_exponents, determinant, solve_exponents


def _rand_fraction(rng: random.Random, lo: int = -4, hi: int = 4) -> Fraction:
    num = rng.randint(lo, hi)
    den = rng.randint(1, 4)
    return Fraction(num, den)


def check_rank_determinant_equivalence(trials: int = 40, seed: int = 20261218) -> dict:
    """For random 3x3 rational matrices: rank == 3 iff det != 0."""
    rng = random.Random(seed)
    failures = []
    singular_count = 0
    for t in range(trials):
        entries = []
        for _ in range(3):
            row = []
            for _ in range(3):
                f = _rand_fraction(rng)
                row.append(sp.Rational(f.numerator, f.denominator))
            entries.append(row)
        mat = sp.Matrix(entries)
        r = int(mat.rank())
        d = mat.det()
        if (r == 3) != (d != 0):
            failures.append({"trial": t, "rank": r, "det": str(d)})
        if d == 0:
            singular_count += 1
    return {
        "name": "rank_determinant_equivalence",
        "trials": trials,
        "seed": seed,
        "singular_cases": singular_count,
        "failures": failures,
        "passed": len(failures) == 0,
    }


def check_dimension_algebra(seed: int = 7, trials: int = 50) -> dict:
    """Dimension vectors form an abelian group under multiplication."""
    rng = random.Random(seed)
    failures = []
    for t in range(trials):
        a = Dim(tuple(Fraction(rng.randint(-3, 3)) for _ in range(7)))
        b = Dim(tuple(Fraction(rng.randint(-3, 3)) for _ in range(7)))
        c = Dim(tuple(Fraction(rng.randint(-3, 3)) for _ in range(7)))
        if not ((a * b) * c == a * (b * c)):
            failures.append({"trial": t, "law": "associativity"})
        if not (a * b == b * a):
            failures.append({"trial": t, "law": "commutativity"})
        if not ((a / b) * b == a):
            failures.append({"trial": t, "law": "inverse"})
    return {
        "name": "dimension_group_laws",
        "trials": trials,
        "seed": seed,
        "failures": failures,
        "passed": len(failures) == 0,
    }


def check_exponent_roundtrip(seed: int = 11, trials: int = 30) -> dict:
    """Random rational exponents of a finite basis round-trip through apply/solve."""
    rng = random.Random(seed)
    basis = {
        "G": Dim.make(M=-1, L=3, T=-2),
        "hbar": Dim.make(M=1, L=2, T=-1),
        "c": Dim.make(L=1, T=-1),
    }
    failures = []
    for t in range(trials):
        exps = {k: Fraction(rng.randint(-3, 3), rng.randint(1, 3)) for k in basis}
        target = apply_exponents(basis, exps)
        res = solve_exponents(basis, target)
        if not res.consistent or res.exponents != exps:
            failures.append({"trial": t, "expected": {k: str(v) for k, v in exps.items()}, "got": res.to_dict()})
    return {
        "name": "exponent_roundtrip",
        "trials": trials,
        "seed": seed,
        "failures": failures,
        "passed": len(failures) == 0,
    }


def run_property_checks() -> dict:
    results = [
        check_rank_determinant_equivalence(),
        check_dimension_algebra(),
        check_exponent_roundtrip(),
    ]
    return {
        "checks": results,
        "passed": all(r["passed"] for r in results),
    }
