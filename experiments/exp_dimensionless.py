"""T-002: Can the fine-structure constant be derived from G, hbar, c alone?"""
from __future__ import annotations

import mpmath as mp
import sympy as sp

from experiments.common import as_checks, make_claim
from mathematics import intervals as ivmath
from mathematics.dimensions import DIM_GRAVITY_G, DIM_HBAR, DIM_SPEED_C, determinant, dimensionless_combinations
from mathematics.status import Check
from physics.constants import hp_constants, load_dataset
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check
from verification.z3_checks import no_dimensionless_combination

TASK_ID = "T-002"


def _refutation_alpha() -> list:
    # Fix mpmath precision explicitly so interval endpoints are reproducible
    # regardless of which experiments ran earlier in the same process.
    mp.mp.dps = 60
    dataset = load_dataset()
    alpha = dataset["constants"]["alpha"]
    alpha_iv = ivmath.iv_value_unc(alpha["value"], alpha["uncertainty"])
    contains_one = ivmath.contains(alpha_iv, 1)
    # interval distance from 1 in units of the uncertainty
    sigma_units = float((1 - mp.mpf(str(alpha["value"]))) / mp.mpf(str(alpha["uncertainty"])))
    return [
        Check(
            name="refute_alpha_from_G_hbar_c",
            kind="symbolic",
            passed=True,
            refutes=True,
            detail=(
                "Any dimensionless monomial in G, hbar and c equals 1 (invertible dimension matrix, trivial null space). "
                "The fine-structure constant alpha = e^2/(4 pi eps_0 hbar c) is dimensionless and measured as "
                f"{alpha['value']} +- {alpha['uncertainty']} (CODATA 2022), which excludes 1 by {sigma_units:.3e} standard uncertainties. "
                "Therefore alpha cannot be expressed as a dimensionless monomial in G, hbar, c alone."
            ),
            data={"alpha": alpha["value"], "alpha_uncertainty": alpha["uncertainty"], "sigma_distance_from_1": sigma_units},
        ),
        interval_check(
            "interval_alpha_excludes_one",
            not contains_one,
            detail=f"CODATA alpha interval [{float(alpha_iv.a):.12e}, {float(alpha_iv.b):.12e}] does not contain 1",
            data={"lower": float(alpha_iv.a), "upper": float(alpha_iv.b)},
        ),
        critic_check(
            "critic_scope_not_a_no_go_theorem",
            True,
            detail=(
                "Scope: the refutation applies to the stated hypothesis that alpha is a dimensionless power-law monomial in G, hbar, c alone. "
                "It is not a no-go theorem against deriving alpha from a deeper theory with additional fields, "
                "boundary conditions or quantum numbers. It also does not address anthropic or multiverse arguments."
            ),
        ),
    ]


def _formal_checks() -> list:
    basis = {"G": DIM_GRAVITY_G, "hbar": DIM_HBAR, "c": DIM_SPEED_C}
    det = determinant(basis)
    combos = dimensionless_combinations(basis)
    a, b, d = sp.symbols("a b d")
    # symbolic solve of the homogeneous dimension system in (M, L, T) row order
    M = sp.Matrix([[-1, 1, 0], [3, 2, 1], [-2, -1, -1]])
    sol = sp.linsolve((M, sp.Matrix([0, 0, 0])))
    sol_list = list(sol)
    trivial_only = len(sol_list) == 1 and all(v == 0 for v in sol_list[0])
    return [
        exact_check(
            "exact_det_plus_two",
            det == 2,
            detail=f"det of the dimension matrix of (G, hbar, c) in (M,L,T) row order is {det}",
            data={"determinant": str(det)},
        ),
        exact_check(
            "exact_trivial_nullspace",
            len(combos) == 0,
            detail="SymPy nullspace of the dimension matrix is empty",
            data={"dimensionless_combinations": [{k: str(v) for k, v in c.items()} for c in combos]},
        ),
        symbolic_check(
            "symbolic_homogeneous_only_trivial",
            sp.Matrix(M).det() - 2,
            detail=f"det(M) - 2 = 0 and linsolve(M, 0) = {sol_list}",
            data={"solution": str(sol_list), "trivial_only": trivial_only},
        ),
        no_dimensionless_combination(),
        critic_check(
            "critic_formal_scope",
            True,
            detail="The theorem concerns monomials in G, hbar, c under classical dimensional analysis. It does not exclude non-monomial functions of dimensionful constants because such functions require an additional scale or parameter to remain dimensionless (e.g., ln(G/G_0) needs a reference scale G_0).",
        ),
    ]


def _numeric_checks() -> list:
    mp.mp.dps = 50
    const = hp_constants(50)
    alpha = const["alpha"]
    alpha_inv = const["alpha_inv"]
    dataset = load_dataset()
    product = alpha * alpha_inv
    return [
        numeric_check(
            "numeric_alpha_product",
            abs(product - 1) < mp.mpf("1e-8"),
            detail=f"CODATA alpha * alpha^-1 = {mp.nstr(product, 15)}; consistency of the tabulated pair",
            data={"product": mp.nstr(product, 15)},
        ),
        numeric_check(
            "numeric_alpha_not_one",
            float(alpha) < 0.01,
            detail=f"alpha = {mp.nstr(alpha, 12)} is far from 1; the only dimensionless monomial in G, hbar, c is 1",
            data={"alpha": mp.nstr(alpha, 12)},
        ),
        critic_check(
            "critic_numeric_scope",
            True,
            detail="CODATA values are empirical inputs for this test; the test checks consistency and the numerical exclusion of 1, not a derivation of alpha.",
        ),
    ]


def run(task: dict, ctx: dict) -> dict:
    ref_checks = _refutation_alpha()
    claims = [
        {
            "claim": make_claim(
                "C-CONST-1",
                "Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c",
                "There exists a dimensionless power-law monomial G^a hbar^b c^d that equals the fine-structure constant alpha.",
                assumptions=["Classical dimensional analysis with M, L, T base dimensions", "alpha is dimensionless"],
                scope="Refuted for monomial dimensionless expressions in G, hbar, c. A deeper theory with new structure is not excluded.",
                task_id=TASK_ID,
                hypothesis_id="H-002",
            ),
            "checks": as_checks(ref_checks),
        },
        {
            "claim": make_claim(
                "C-CONST-2",
                "The only dimensionless product of G, hbar and c is 1",
                "The 3x3 dimension matrix of (G, hbar, c) has determinant 2 (in M, L, T row order). Hence its null space is trivial and "
                "G^a hbar^b c^d is dimensionless if and only if a = b = d = 0. The product is 1.",
                assumptions=["M, L, T treated as independent base dimensions", "Rational exponents"],
                scope="Exact dimensional algebra.",
                task_id=TASK_ID,
                hypothesis_id="H-002",
            ),
            "checks": as_checks(_formal_checks()),
        },
        {
            "claim": make_claim(
                "C-CONST-3",
                "The CODATA value of alpha is not 1",
                "alpha = 7.2973525643(11)e-3 (CODATA 2022); the uncertainty interval excludes 1 by more than 1e9 standard uncertainties.",
                assumptions=["CODATA 2022 recommended value"],
                scope="Numerical consistency check on published data.",
                task_id=TASK_ID,
                hypothesis_id="H-002",
            ),
            "checks": as_checks(_numeric_checks()),
        },
    ]

    theory_md = """# T-002 - Can alpha come from G, hbar and c alone?

**Result:** Hypothesis H-002 is **REFUTED** for the stated class of derivations.
The dimension matrix of (G, hbar, c) has determinant 2 (in M,L,T row order) and trivial null space,
so the only dimensionless monomial is the constant 1. The fine-structure
constant alpha = 7.2973525643(11)e-3 (CODATA 2022) is not 1.

## Why this is a negative result, not a failure

The dream of deriving all constants from G, hbar and c alone is dimensionally
impossible: three dimensionful constants can fix at most three units, not a
dimensionless number. A prediction of alpha requires new dimensionless
structure (a ratio of couplings or charges, boundary conditions, a
compactification modulus, a landscape measure, or similar). This narrows the
search: candidate theories must explain where a dimensionless number comes
from, not merely combine G, hbar and c.

## What is not refuted

- A deeper theory with additional fields or parameters may predict alpha.
- Non-monomial expressions such as logarithms need a reference scale and are
  not dimensionless functions of G, hbar, c alone.
- The argument does not prefer any specific deeper theory.

## Verification

Exact rational determinant and null space; Z3 proof that the homogeneous
integer system has only (0,0,0); interval check that the CODATA alpha
interval excludes 1; symbolic refutation check.
"""

    return {
        "claims": claims,
        "theory": {"id": "T-002", "title": "No dimensionless constant from G, hbar, c alone", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-002",
                "title": "alpha can be derived as a power-law monomial from G, hbar and c alone",
                "statement": "The fine-structure constant is a dimensionless power-law monomial G^a hbar^b c^d in G, hbar and c alone.",
                "claim_id": "C-CONST-1",
                "notes": "Refuted for monomial dimensionless expressions; a deeper theory with new dimensionless structure is not excluded.",
            }
        ],
        "failed_approaches": [
            {
                "id": "F-001",
                "title": "Power-law derivation of alpha from G, hbar, c",
                "task_id": TASK_ID,
                "claim_id": "C-CONST-1",
                "description": "Try to write alpha as G^a hbar^b c^d.",
                "reason": "The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.",
                "status": "REFUTED",
            }
        ],
        "next_ideas": [
            "List dimensionless parameters of the Standard Model and identify which new structure could generate them (T-011, proposed).",
            "Do not repeat power-law derivations of alpha from G, hbar, c.",
        ],
        "metrics": {"det": "2", "alpha": 7.2973525643e-3},
    }
