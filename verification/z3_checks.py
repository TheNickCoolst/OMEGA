"""Z3/SMT proofs for exact integer exponent questions."""
from __future__ import annotations

from z3 import Int, Or, Solver, sat, unsat

from mathematics.status import Check


def _prove_unique(eqs_builder, target, name: str, detail: str) -> Check:
    """Prove existence and uniqueness of an integer solution with Z3."""
    a, b, c = Int("a"), Int("b"), Int("c")
    try:
        solver = Solver()
        solver.add(*eqs_builder(a, b, c))
        exists = solver.check()
        solver2 = Solver()
        solver2.add(*eqs_builder(a, b, c))
        solver2.add(Or(a != target[0], b != target[1], c != target[2]))
        unique = solver2.check()
        passed = exists == sat and unique == unsat
        return Check(
            name=name,
            kind="z3",
            passed=passed,
            detail=detail if passed else f"exists={exists}, uniqueness_check={unique}",
            data={
                "solver_exists": str(exists),
                "solver_unique": str(unique),
                "claimed_solution": list(target),
                "encoding": "integer doubled exponents (a,b,c) = 2*(x_G, x_hbar, x_c)",
            },
        )
    except Exception as exc:  # pragma: no cover - z3 availability failure
        return Check(name=name, kind="z3", passed=False, detail=f"z3 error: {exc}")


def planck_length_unique() -> Check:
    # Doubled exponents of G, hbar, c giving dimension length (M^0 L^1 T^0):
    # L: 3a + 2b + c = 2, M: -a + b = 0, T: -2a - b - c = 0.
    return _prove_unique(
        lambda a, b, c: [3 * a + 2 * b + c == 2, -a + b == 0, -2 * a - b - c == 0],
        (1, 1, -3),
        "z3_planck_length_exponents_unique",
        "Z3 proves a=1,b=1,c=-3 is the unique integer solution (halved: 1/2, 1/2, -3/2)",
    )


def planck_time_unique() -> Check:
    # L: 3a+2b+c=0, M: -a+b=0, T: -2a-b-c=2 -> a=1,b=1,c=-5
    return _prove_unique(
        lambda a, b, c: [3 * a + 2 * b + c == 0, -a + b == 0, -2 * a - b - c == 2],
        (1, 1, -5),
        "z3_planck_time_exponents_unique",
        "Z3 proves a=1,b=1,c=-5; halved exponents (1/2, 1/2, -5/2)",
    )


def planck_mass_unique() -> Check:
    # L: 3a+2b+c=0, M: -a+b=2, T: -2a-b-c=0 -> a=-1,b=1,c=1
    return _prove_unique(
        lambda a, b, c: [3 * a + 2 * b + c == 0, -a + b == 2, -2 * a - b - c == 0],
        (-1, 1, 1),
        "z3_planck_mass_exponents_unique",
        "Z3 proves a=-1,b=1,c=1; halved exponents (-1/2, 1/2, 1/2)",
    )


def no_dimensionless_combination() -> Check:
    # Dimensionless combination of G, hbar, c requires all three equations = 0.
    a, b, c = Int("a"), Int("b"), Int("c")
    try:
        equations = [3 * a + 2 * b + c == 0, -a + b == 0, -2 * a - b - c == 0]
        extra = Or(a != 0, b != 0, c != 0)
        s1 = Solver()
        s1.add(*equations, extra)
        no_nontrivial = s1.check() == unsat
        s2 = Solver()
        s2.add(*equations)
        trivial_exists = s2.check() == sat
        passed = no_nontrivial and trivial_exists
        return Check(
            name="z3_no_dimensionless_G_hbar_c",
            kind="z3",
            passed=passed,
            detail="Z3 proves the only dimensionless integer combination of G, hbar, c is the trivial one (0,0,0)",
            data={"no_nontrivial_solution": str(no_nontrivial), "trivial_solution_exists": str(trivial_exists)},
        )
    except Exception as exc:  # pragma: no cover
        return Check(name="z3_no_dimensionless_G_hbar_c", kind="z3", passed=False, detail=f"z3 error: {exc}")


def run_z3_checks() -> list[Check]:
    return [
        planck_length_unique(),
        planck_time_unique(),
        planck_mass_unique(),
        no_dimensionless_combination(),
    ]
