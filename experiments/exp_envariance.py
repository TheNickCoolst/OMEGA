"""T-010: Origin of quantum probabilities: envariance and the Born rule.

Finite-dimensional toy model of envariance for a pure entangled state
|psi> = sum_i c_i |s_i>|e_i>. Exact symbolic checks show that a swap of two
branches is envariant iff |c_i| = |c_j| and only then is the reduced state
swap-invariant. A conditional counting derivation shows that additivity and
envariant invariance fix rational Born weights p_i = |c_i|^2. Both additional
postulates are interpretational assumptions; the physical Born-rule claim is
recorded as HYPOTHESIS H-012.
"""
from __future__ import annotations

import time

from experiments.common import as_checks, make_claim
from physics import envariance as env
from verification.checks import critic_check

TASK_ID = "T-010"


def run(task: dict, ctx: dict) -> dict:
    start = time.perf_counter()
    symbolic_exact, numeric, extra = env.run_checks()
    metrics = extra["metrics"]
    analysis = metrics["analysis"]
    critic_map = extra["critic"][0]
    critic_prob = extra["critic"][1]
    critic_scope = extra["critic"][2]
    runtime_s = time.perf_counter() - start

    by_name = {c.name: c for c in symbolic_exact + numeric}

    checks_c1 = [
        by_name["symbolic_equal_amplitude_envariance"],
        by_name["symbolic_swap_linear_solution"],
        by_name["symbolic_unequal_unitarity_condition"],
        by_name["symbolic_reduced_state_swap_condition"],
        by_name["exact_rational_swap_and_reduced_states"],
        critic_map,
        critic_scope,
    ]
    checks_c2 = [
        by_name["symbolic_counting_born_weights"],
        by_name["exact_rational_counting_born_weights"],
        critic_map,
        critic_prob,
        critic_scope,
    ]
    checks_c3 = [
        by_name["numeric_equal_amplitude_envariance"],
        by_name["numeric_unequal_amplitude_defect"],
        by_name["numeric_phase_independence_reduced_state"],
        by_name["numeric_rational_counting_matches_born"],
        by_name["numeric_numerical_stability"],
        critic_map,
        critic_prob,
        critic_scope,
    ]

    eq_env = metrics["equal_env_error"]
    eq_rho = metrics["equal_reduced_error"]
    defect = metrics["unequal_min_defect"]
    phase_err = metrics["phase_error"]
    count_err = metrics["counting_error"]
    alt_dev = metrics["alternative_deviation"]
    pairs = metrics["equal_pairs"]
    unequal_cases = analysis["unequal_cases"]

    claims = [
        {
            "claim": make_claim(
                "C-ENV-1",
                "Swap envariance of a finite-dimensional entangled state holds iff the swapped amplitudes have equal magnitude, and only then is the reduced state swap-invariant",
                "For |psi> = sum_i c_i |s_i>|e_i> with orthonormal system and environment bases and "
                "nonzero amplitudes, let U_S swap two system states i, j. Solving "
                "U_E U_S |psi> = lambda |psi> for a general environment unitary U_E gives a unique "
                "anti-diagonal swap matrix with b = lambda c_i/c_j and c = lambda c_j/c_i. Unitarity "
                "requires |c_i| = |c_j|; for positive amplitudes this is c_i = c_j. For equal magnitudes "
                "and arbitrary phases the phase-adjusted unitary U_E restores |psi> exactly, and the "
                "reduced state rho_S = Tr_E |psi><psi| is invariant under U_S. For unequal magnitudes no "
                "unitary environment swap restores |psi> and rho_S = diag(|c_1|^2, |c_2|^2) changes under "
                "the swap. Exact rational check: (1/sqrt(2), 1/sqrt(2)) is restored with rho_S = diag(1/2,1/2); "
                "(3/5, 4/5) has c_1^2 - c_2^2 = -7/25 != 0 and rho_S = diag(9/25, 16/25) is not swap-invariant.",
                assumptions=[
                    "Finite-dimensional pure state |psi> = sum_i c_i |s_i>|e_i> with orthonormal system states |s_i> and orthonormal environment states |e_i>",
                    "Nonzero amplitudes c_i (at least for the swapped pair)",
                    "U_S swaps |s_i> and |s_j> and fixes the other system states; U_E is a unitary on the environment and may carry arbitrary phases",
                    "For the two-branch symbolic proof the environment dimension is 2; the reduced-state check is general in the number of branches",
                ],
                scope=(
                    "Exact algebraic statement about swap envariance and reduced-state invariance in a "
                    "finite-dimensional toy Hilbert space. It is a theorem about unitaries and density "
                    "matrices, not a statement about measurement probabilities or the Born rule."
                ),
                task_id=TASK_ID,
                hypothesis_id="",
            ),
            "checks": as_checks(checks_c1),
        },
        {
            "claim": make_claim(
                "C-ENV-2",
                "Conditional on additivity over orthogonal refinements and envariant invariance of outcome probabilities, envariance fixes rational Born weights p_i = |c_i|^2",
                "Assume (P1) additivity: the probability of an outcome that is a union of orthogonal "
                "fine-grained branches equals the sum of the branch probabilities, and (P2) envariant "
                "invariance: an envariant swap of the system does not change outcome probabilities. "
                "For N equal-amplitude fine-grained branches, (P2) makes all branch probabilities equal "
                "and normalisation gives 1/N each. Grouping n_i branches for outcome i with "
                "|c_i|^2 = n_i/N and sum_i n_i = N gives p_i = n_i/N = |c_i|^2 by (P1). The symbolic "
                "and exact rational checks verify this for branch counts (1,3), (2,3,4) and (1,1,2,4). "
                "A permutation-symmetric alternative q_i = p_i^2 / sum_j p_j^2 is compatible with "
                "equal-branch symmetry but fails grouping additivity: for (1/4, 3/4) it gives "
                "(1/10, 9/10) instead of (1/4, 3/4).",
                assumptions=[
                    "P1 (additivity): probabilities of mutually exclusive orthogonal outcomes add",
                    "P2 (envariant invariance): envariant transformations of the system leave outcome probabilities unchanged",
                    "Normalisation: probabilities of an exhaustive orthogonal outcome set sum to 1",
                    "Rational squared amplitudes |c_i|^2 = n_i/N with positive integers n_i, N; continuous extension to arbitrary real amplitudes is not proved here",
                    "Finite-dimensional pure entangled state as in C-ENV-1",
                ],
                scope=(
                    "Conditional algebraic theorem: IF P1 and P2 hold THEN rational Born weights follow. "
                    "P1 and P2 are interpretational postulates about probability, not theorems of unitary "
                    "quantum mechanics. The physical Born-rule claim and the continuity extension remain "
                    "HYPOTHESIS H-012."
                ),
                task_id=TASK_ID,
                hypothesis_id="",
            ),
            "checks": as_checks(checks_c2),
        },
        {
            "claim": make_claim(
                "C-ENV-3",
                "Finite-dimensional numerical checks confirm equal-amplitude envariance, unequal-amplitude defects and rational counting",
                f"For n in {{2,3,4}} equal-amplitude states with fixed phases and all {pairs} tested branch swaps, "
                "the phase-adjusted U_E is unitary and ||U_E U_S psi - psi|| stays within the predeclared "
                "1e-12 tolerance; the reduced state equals I/n within that tolerance and is swap-invariant. "
                "For unequal positive amplitudes in n=2 and n=3, every tested unequal swap changes the reduced "
                f"state with minimum Frobenius defect {defect:.3f} over {unequal_cases} swaps. Equal-amplitude "
                "reduced states with different phase sets agree within the predeclared 1e-12 tolerance. On "
                f"rational branch counts {analysis['rational_cases']}, grouped weights n_i/N equal "
                "|sqrt(n_i/N)|^2 within that tolerance, while the symmetric alternative p^2/sum(p^2) deviates "
                f"by up to {alt_dev:.3f}.",
                assumptions=[
                    "Numerical finite-dimensional states with n in {2,3,4}, fixed deterministic phase sets PHASE_SETS and fixed unequal amplitude tuples",
                    "All swaps of branch pairs are tested for equal amplitudes; for unequal amplitudes all pairs with different squared magnitudes are tested",
                    "Rational branch counts (1,3), (2,3,4) and (1,1,2,4) with squared amplitudes exactly n_i/N in floating point",
                ],
                scope=(
                    "Numerical illustration of the algebraic statements for small finite-dimensional toy "
                    "states and fixed parameters. It does not test physical measurement statistics and "
                    "makes no claim that the Born rule is derived without assumptions."
                ),
                task_id=TASK_ID,
                hypothesis_id="",
            ),
            "checks": as_checks(checks_c3),
        },
    ]

    symbolic_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in symbolic_exact
    )
    numeric_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in numeric
    )
    theory_md = f"""# T-010 - Origin of quantum probabilities: envariance and the Born rule

**Result:** In a finite-dimensional toy model, swap envariance of a pure
entangled state |psi> = sum_i c_i |s_i>|e_i> holds iff the swapped amplitudes
have equal magnitude; only then is the reduced system state invariant under
the system swap (C-ENV-1, **FORMALLY_VERIFIED**). Given two explicit
probability postulates - additivity over orthogonal refinements (P1) and
envariant invariance of outcome probabilities (P2) - equal-amplitude
envariance plus rational fine-graining fixes p_i = n_i/N = |c_i|^2 for
rational squared amplitudes (C-ENV-2, **FORMALLY_VERIFIED**, conditional on
P1 and P2). Numerical checks for n = 2, 3, 4 confirm the algebra and show
that a permutation-symmetric alternative fails additivity (C-ENV-3,
**NUMERICALLY_SUPPORTED**).

**The Born rule is not derived from unitary quantum mechanics without
assumptions.** P1 and P2 are interpretational postulates. The physical claim
that envariance plus additivity plus continuity singles out the Born rule as
the probability rule for quantum measurements is recorded as hypothesis
**H-012** and remains **HYPOTHESIS**.

## Setup

- Pure state |psi> = sum_i c_i |s_i>|e_i> with orthonormal system states
  |s_i> and orthonormal environment states |e_i>, amplitudes c_i != 0.
- Swap unitaries: U_S swaps |s_i> <-> |s_j>; an environment unitary U_E acts
  on the |e_i>.
- Envariance of the swap: there is a unitary U_E with
  U_E U_S |psi> = |psi> up to a phase.
- Reduced state rho_S = Tr_E |psi><psi|; in the branch basis it is
  diagonal with entries |c_i|^2.

## Results

### C-ENV-1 - Algebraic theorem (FORMALLY_VERIFIED)

Solving U_E U_S |psi> = lambda |psi> for a general 2x2 environment matrix
gives a unique anti-diagonal matrix with b = lambda c_1/c_2 and
c = lambda c_2/c_1. Unitarity requires |c_1| = |c_2| (for positive amplitudes
c_1 = c_2). For equal magnitudes, the phase-adjusted swap
|e_1> -> (c_2/c_1)|e_2>, |e_2> -> (c_1/c_2)|e_1> restores |psi> exactly for
arbitrary phases, and rho_S = diag(1/2, 1/2) is swap-invariant. For unequal
amplitudes the reduced state diag(|c_1|^2, |c_2|^2) changes under U_S.

### C-ENV-2 - Conditional counting derivation (FORMALLY_VERIFIED)

Postulates:

- **P1 (additivity):** the probability of an outcome that is a union of
  orthogonal fine-grained branches is the sum of branch probabilities.
- **P2 (envariant invariance):** an envariant swap of the system does not
  change outcome probabilities.

With N equal fine-grained branches, P2 makes the branch probabilities equal
and normalisation gives 1/N each. Grouping n_i branches for outcome i with
|c_i|^2 = n_i/N and sum_i n_i = N gives p_i = n_i/N = |c_i|^2. This is exact
for rational squared amplitudes. The symmetric alternative
q_i = p_i^2 / sum_j p_j^2 satisfies equal-branch symmetry but fails grouping:
for (1/4, 3/4) it gives (1/10, 9/10). Thus P1 (or an equivalent refinement
postulate) is the minimal extra probability assumption needed to pass from
equal amplitudes to unequal magnitudes.

### C-ENV-3 - Numerical checks (NUMERICALLY_SUPPORTED)

- Equal amplitudes (n = 2, 3, 4; fixed phase sets; {pairs} swaps):
  max ||U_E U_S psi - psi|| = {eq_env:.2e};
  max reduced-state invariant error = {eq_rho:.2e};
  max trace error = {metrics['equal_trace_error']:.2e};
  minimum eigenvalue = {metrics['equal_min_eigenvalue']:.2e}.
- Unequal amplitudes (n = 2 and n = 3; {unequal_cases} swaps):
  minimum reduced-state Frobenius defect = {defect:.3f}.
- Phase independence of equal-amplitude reduced states: {phase_err:.2e}.
- Rational counting cases {analysis['rational_cases']}:
  max |n_i/N - |sqrt(n_i/N)|^2| = {count_err:.2e};
  max deviation of the symmetric alternative = {alt_dev:.3f}.

## Exact and symbolic checks

{symbolic_rows}

## Numeric checks

{numeric_rows}

## Theorem vs interpretation map

1. **Algebraic identities (theorems):** swap envariance criterion
   |c_i| = |c_j|, reduced-state swap invariance for equal magnitudes,
   phase independence of rho_S (C-ENV-1).
2. **Conditional theorem:** P1 + P2 + normalisation imply p_i = |c_i|^2 on
   rational squared amplitudes (C-ENV-2).
3. **Interpretational assumptions (not derived):** P1 additivity, P2
   envariant invariance of outcome probabilities, identification of these
   probabilities with measured frequencies or subjective degrees of belief,
   and extension from rational to arbitrary real amplitudes by continuity.
   Decision-theoretic bridges (for example assumptions about preferences or
   non-contextuality) are additional and are not proved here.

There is no circularity: the swap algebra never assumes p = |c|^2. The
argument is conditional, not assumption-free.

## Scope note

Finite-dimensional toy model only. Pure states with orthonormal branch
structure, single copy, swaps up to n = 4. No mixed states, POVMs, continuum,
field-theory or gravity claim. The physical Born-rule claim is **HYPOTHESIS
H-012**. Runtime for this experiment: {runtime_s:.3f} s.
"""
    return {
        "claims": claims,
        "theory": {"id": "T-010", "title": "Origin of quantum probabilities: envariance and the Born rule", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-012",
                "title": "Envariance plus additivity and continuity singles out the Born rule as the quantum probability assignment",
                "statement": (
                    "For finite-dimensional quantum measurements, envariant invariance of outcome "
                    "probabilities (P2), additivity over orthogonal refinements (P1) and continuity in "
                    "the amplitudes single out p_i = |c_i|^2 as the unique probability assignment."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-010 and kept HYPOTHESIS: the algebraic envariance criterion is "
                    "FORMALLY_VERIFIED in C-ENV-1 and the rational counting step conditional on P1/P2 is "
                    "FORMALLY_VERIFIED in C-ENV-2, but P1, P2, the physical probability interpretation "
                    "and the continuity extension are interpretational assumptions, not theorems of "
                    "unitary quantum mechanics."
                ),
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Compare envariance-based probability arguments with decision-theoretic derivations (Deutsch-Wallace) under explicit assumption lists.",
            "Extend finite-dimensional envariance checks to mixed states and POVM elements as a separate task.",
        ],
        "metrics": {
            "equal_env_error": eq_env,
            "equal_reduced_error": eq_rho,
            "unequal_min_defect": defect,
            "phase_error": phase_err,
            "counting_error": count_err,
            "alternative_deviation": alt_dev,
            "equal_pairs": pairs,
            "runtime_seconds": round(runtime_s, 3),
        },
    }
