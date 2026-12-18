"""Exact dimensional analysis over the seven SI base dimensions.

A dimension is a vector of rational exponents (M, L, T, I, Theta, N, J).
Questions such as "which product of G, hbar and c has dimension length?" or
"does a dimensionless combination of G, hbar and c exist?" reduce to exact
rational linear algebra. Nothing is rounded.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable

import sympy as sp

BASE_DIMENSIONS = ("M", "L", "T", "I", "Theta", "N", "J")
N_DIM = len(BASE_DIMENSIONS)


def _fracs(values: Iterable) -> tuple[Fraction, ...]:
    return tuple(Fraction(v) for v in values)


@dataclass(frozen=True)
class Dim:
    exps: tuple[Fraction, ...] = (Fraction(0),) * N_DIM

    @classmethod
    def make(cls, **kwargs) -> "Dim":
        values = [Fraction(0)] * N_DIM
        for key, val in kwargs.items():
            values[BASE_DIMENSIONS.index(key)] = Fraction(val)
        return cls(tuple(values))

    @classmethod
    def from_list(cls, values: Iterable) -> "Dim":
        vals = _fracs(values)
        if len(vals) != N_DIM:
            raise ValueError(f"expected {N_DIM} exponents, got {len(vals)}")
        return cls(vals)

    def to_list(self) -> list[str]:
        return [str(v) for v in self.exps]

    def __mul__(self, other: "Dim") -> "Dim":
        return Dim(tuple(a + b for a, b in zip(self.exps, other.exps)))

    def __truediv__(self, other: "Dim") -> "Dim":
        return Dim(tuple(a - b for a, b in zip(self.exps, other.exps)))

    def __pow__(self, power) -> "Dim":
        p = Fraction(power)
        return Dim(tuple(a * p for a in self.exps))

    def is_dimensionless(self) -> bool:
        return all(v == 0 for v in self.exps)

    def __str__(self) -> str:
        parts = []
        for name, val in zip(BASE_DIMENSIONS, self.exps):
            if val != 0:
                parts.append(f"{name}^{val}")
        return " ".join(parts) if parts else "1"


# Common dimensions: (M, L, T, I, Theta, N, J)
DIM_LENGTH = Dim.make(L=1)
DIM_MASS = Dim.make(M=1)
DIM_TIME = Dim.make(T=1)
DIM_ENERGY = Dim.make(M=1, L=2, T=-2)
DIM_TEMPERATURE = Dim.make(Theta=1)
DIM_ENTROPY = Dim.make(M=1, L=2, T=-2, Theta=-1)
DIM_CHARGE = Dim.make(I=1, T=1)
DIM_ANGULAR_MOMENTUM = Dim.make(M=1, L=2, T=-1)
DIM_GRAVITY_G = Dim.make(M=-1, L=3, T=-2)
DIM_HBAR = Dim.make(M=1, L=2, T=-1)
DIM_SPEED_C = Dim.make(L=1, T=-1)
DIM_BOLTZMANN = Dim.make(M=1, L=2, T=-2, Theta=-1)
DIM_ELECTRIC_FIELD = Dim.make(M=1, L=1, T=-3, I=-1)


@dataclass
class SolveResult:
    exponents: dict[str, Fraction] | None
    consistent: bool
    unique: bool
    rank: int
    n_unknowns: int
    nullspace: list[list[Fraction]]
    message: str

    def to_dict(self) -> dict:
        return {
            "exponents": {k: str(v) for k, v in self.exponents.items()} if self.exponents else None,
            "consistent": self.consistent,
            "unique": self.unique,
            "rank": self.rank,
            "n_unknowns": self.n_unknowns,
            "nullspace": [[str(x) for x in vec] for vec in self.nullspace],
            "message": self.message,
        }


def dimension_matrix(basis: dict[str, Dim]) -> tuple[list[str], sp.Matrix]:
    names = list(basis.keys())
    rows = []
    for i in range(N_DIM):
        rows.append([sp.Rational(basis[n].exps[i].numerator, basis[n].exps[i].denominator) for n in names])
    return names, sp.Matrix(rows)


def _to_fraction(expr) -> Fraction:
    r = sp.Rational(expr)
    return Fraction(int(r.p), int(r.q))


def solve_exponents(basis: dict[str, Dim], target: Dim) -> SolveResult:
    """Solve product(basis_i ** x_i) = target exactly."""
    names, A = dimension_matrix(basis)
    t = sp.Matrix([sp.Rational(v.numerator, v.denominator) for v in target.exps])
    rank = int(A.rank())
    aug_rank = int(A.row_join(t).rank())
    nullspace = [
        [_to_fraction(v) for v in vec] for vec in A.nullspace()
    ]
    if rank != aug_rank:
        return SolveResult(None, False, False, rank, len(names), nullspace, "inconsistent: target is not in the span")
    sol_set = sp.linsolve((A, t))
    sols = list(sol_set)
    if len(sols) != 1:
        return SolveResult(None, True, False, rank, len(names), nullspace, "ambiguous: solution set is not a single point")
    sol = sols[0]
    if sol.free_symbols:
        return SolveResult(None, True, False, rank, len(names), nullspace, "underdetermined: free parameters remain")
    exps = {name: _to_fraction(val) for name, val in zip(names, sol)}
    unique = rank == len(names)
    return SolveResult(exps, True, unique, rank, len(names), nullspace, "unique solution" if unique else "determined solution")


def dimensionless_combinations(basis: dict[str, Dim]) -> list[dict[str, Fraction]]:
    """All independent products of basis quantities with dimension 1."""
    names, A = dimension_matrix(basis)
    result = []
    for vec in A.nullspace():
        fracs = [_to_fraction(v) for v in vec]
        result.append({name: val for name, val in zip(names, fracs)})
    return result


def determinant(basis: dict[str, Dim]) -> Fraction | None:
    """Determinant of the square dimension matrix on the active base dimensions.

    Rows are taken in BASE_DIMENSIONS order (M, L, T, ...) and rows that are zero
    for every basis quantity are dropped. Returns None if the active subspace does
    not have the same dimension as the number of basis quantities.
    """
    names, A = dimension_matrix(basis)
    active_rows = [i for i in range(N_DIM) if any(A[i, j] != 0 for j in range(A.shape[1]))]
    if len(active_rows) != A.shape[1]:
        return None
    sub = sp.Matrix([[A[i, j] for j in range(A.shape[1])] for i in active_rows])
    return _to_fraction(sub.det())


def apply_exponents(basis: dict[str, Dim], exponents: dict[str, Fraction]) -> Dim:
    out = Dim()
    for name, power in exponents.items():
        out = out * (basis[name] ** power)
    return out
