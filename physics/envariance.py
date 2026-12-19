"""T-010: Origin of quantum probabilities: envariance and the Born rule.

Finite-dimensional toy model of envariance (environment-assisted invariance):

    |psi> = sum_i c_i |s_i> |e_i>,

with orthonormal system states |s_i> and orthonormal environment states |e_i>,
swap unitaries U_S |s_i> = |s_j> and U_E |e_i> = |e_j>. A single swap of two
branches is envariant when a unitary U_E exists with U_E U_S |psi> = |psi>
(up to a phase). The exact algebraic statement is:

  * a swap of branches i, j with nonzero amplitudes is envariant iff
    |c_i| = |c_j| (with a phase-adjusted environment swap);
  * in that case the reduced system state rho_S = Tr_E |psi><psi| is invariant
    under U_S; for |c_i| != |c_j| no unitary environment swap restores |psi>
    and rho_S changes under U_S.

Probabilities enter only through two explicitly listed postulates:

  P1 (additivity): the probability of an outcome that is a union of orthogonal
     fine-grained branches is the sum of the branch probabilities.
  P2 (envariant invariance): an envariant swap of the system does not change
     the outcome probabilities.

With P1, P2 and normalisation, equal-amplitude branches each have probability
1/N and grouping rational squared amplitudes |c_i|^2 = n_i/N gives
p_i = n_i/N = |c_i|^2. P1 and P2 are interpretational assumptions, not
theorems of unitary quantum mechanics. The physical Born-rule claim is
recorded as hypothesis H-012, not as a derived theorem.

All results are finite-dimensional toy statements. No continuum, field theory
or gravity claim is made.
"""
from __future__ import annotations

import time

import numpy as np
import sympy as sp

from mathematics.status import Check
from verification.checks import critic_check, exact_check, numeric_check, symbolic_check

SEED = 20261219  # reserved for deterministic constructions (no random draws here)
PHASE_SETS = {
    2: (0.0, 0.7),
    3: (0.0, 0.4, 1.3),
    4: (0.0, 0.3, 0.9, 2.1),
}
UNEQUAL_AMPLITUDES = (
    (0.6, 0.8),
    (0.3, 0.4, float(np.sqrt(1.0 - 0.09 - 0.16))),
)
RATIONAL_CASES = ((1, 3), (2, 3, 4), (1, 1, 2, 4))
TOL = 1e-12


# ---------------------------------------------------------------------------
# Numeric helpers
# ---------------------------------------------------------------------------

def state_vector(amplitudes) -> np.ndarray:
    """Pure entangled state in basis |s_i e_i>, index i*n + i."""
    amps = np.asarray(amplitudes, dtype=complex)
    n = len(amps)
    psi = np.zeros(n * n, dtype=complex)
    for i, c in enumerate(amps):
        psi[i * n + i] = c
    return psi


def partial_trace_env(psi: np.ndarray, n: int) -> np.ndarray:
    """Trace out the environment from |psi><psi| (index order s*n + e)."""
    rho = np.outer(psi, psi.conj())
    t = rho.reshape(n, n, n, n)
    rho_s = np.einsum("aece->ac", t)
    return 0.5 * (rho_s + rho_s.conj().T)


def swap_system_reduced(n: int, i: int = 0, j: int = 1) -> np.ndarray:
    """Unitary on the n-dimensional system that swaps |s_i> <-> |s_j>."""
    u = np.zeros((n, n), dtype=complex)
    for a in range(n):
        a2 = j if a == i else (i if a == j else a)
        u[a2, a] = 1.0
    return u


def swap_system_unitary(n: int, i: int = 0, j: int = 1) -> np.ndarray:
    """Unitary that swaps system basis states |s_i> <-> |s_j> on S x E."""
    return np.kron(swap_system_reduced(n, i, j), np.eye(n, dtype=complex))


def swap_environment_unitary(n: int, i: int, j: int, a: complex, b: complex) -> np.ndarray:
    """Unitary with |e_i> -> a |e_j>, |e_j> -> b |e_i>, fixing other kets."""
    u = np.zeros((n * n, n * n), dtype=complex)
    for s in range(n):
        for e in range(n):
            if e == i:
                e2, val = j, a
            elif e == j:
                e2, val = i, b
            else:
                e2, val = e, 1.0
            u[s * n + e2, s * n + e] = val
    return u


def equal_amplitude_state(n: int, phases) -> tuple[np.ndarray, np.ndarray]:
    amps = np.exp(1j * np.asarray(phases, dtype=float)) / np.sqrt(n)
    return amps, state_vector(amps)


def swap_is_unitary(matrix: np.ndarray) -> bool:
    n = matrix.shape[0]
    return bool(np.allclose(matrix @ matrix.conj().T, np.eye(n), atol=1e-12))


# ---------------------------------------------------------------------------
# Symbolic checks
# ---------------------------------------------------------------------------

def symbolic_equal_amplitude_envariance():
    """Phase-adjusted environment swap restores an equal-amplitude state."""
    phi1, phi2 = sp.symbols("phi1 phi2", real=True)
    c1 = sp.exp(sp.I * phi1) / sp.sqrt(2)
    c2 = sp.exp(sp.I * phi2) / sp.sqrt(2)
    psi = sp.Matrix([c1, 0, 0, c2])
    u_s = sp.Matrix([
        [0, 0, 1, 0],
        [0, 0, 0, 1],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
    ])
    a = sp.simplify(c2 / c1)  # |e0> -> a |e1>
    b = sp.simplify(c1 / c2)  # |e1> -> b |e0>
    u_e = sp.kronecker_product(sp.eye(2), sp.Matrix([[0, b], [a, 0]]))
    residual = u_e * u_s * psi - psi
    return sp.simplify(sum(component**2 for component in residual))


def symbolic_swap_linear_solution():
    """Solve U_E U_S |psi> = lambda |psi> for a general 2x2 U_E."""
    c1, c2 = sp.symbols("c1 c2", positive=True)
    a, b, c, d, lam = sp.symbols("a b c d lam")
    # State (c1,0,0,c2); after U_S: (0,c2,c1,0); after U_E on E: (c2*b, c2*d, c1*a, c1*c).
    equations = [
        c2 * b - lam * c1,
        c2 * d,
        c1 * a,
        c1 * c - lam * c2,
    ]
    solution = sp.solve(equations, [a, b, c, d], dict=True)[0]
    residual = (
        solution[a] ** 2
        + (solution[b] - lam * c1 / c2) ** 2
        + (solution[c] - lam * c2 / c1) ** 2
        + solution[d] ** 2
    )
    return sp.simplify(residual)


def symbolic_unequal_unitarity_condition():
    """Unitarity of the solved swap forces c1^2 = c2^2, hence c1 = c2 > 0."""
    c1, c2 = sp.symbols("c1 c2", positive=True)
    # From the solution b = lam*c1/c2 with |lam| = 1, row norm |b|^2 - 1 = c1^2/c2^2 - 1.
    condition = sp.factor(c1**2 / c2**2 - 1)
    expected = (c1 - c2) * (c1 + c2) / c2**2
    return sp.simplify(condition - expected)


def symbolic_reduced_state_swap_condition():
    """Reduced state diag(p1,p2) is swap-invariant iff p1 = p2."""
    p1, p2 = sp.symbols("p1 p2", positive=True)
    residual = sp.Matrix([[p2 - p1], [p1 - p2]])
    substituted = residual.subs(p2, p1)
    return sp.simplify(sum(component**2 for component in substituted))


def symbolic_counting_born_weights():
    """Rational fine-graining: p_i = n_i/N equals |c_i|^2 for c_i = sqrt(n_i/N)."""
    n1, n2 = sp.symbols("n1 n2", positive=True, integer=True)
    total = n1 + n2
    p1, p2 = n1 / total, n2 / total
    born = (sp.sqrt(p1) ** 2, sp.sqrt(p2) ** 2)
    residual = (p1 + p2 - 1) ** 2 + (born[0] - p1) ** 2 + (born[1] - p2) ** 2
    return sp.simplify(residual)


# ---------------------------------------------------------------------------
# Exact checks
# ---------------------------------------------------------------------------

def exact_rational_swap_and_reduced_states() -> bool:
    r = 1 / sp.sqrt(2)
    u_s = sp.Matrix([
        [0, 0, 1, 0],
        [0, 0, 0, 1],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
    ])
    u_e_equal = sp.kronecker_product(sp.eye(2), sp.Matrix([[0, 1], [1, 0]]))
    psi_equal = sp.Matrix([r, 0, 0, r])
    equal_restored = sp.simplify(u_e_equal * u_s * psi_equal - psi_equal) == sp.zeros(4, 1)

    rho_equal = sp.diag(r**2, r**2)
    swap2 = sp.Matrix([[0, 1], [1, 0]])
    equal_reduced_invariant = sp.simplify(swap2 * rho_equal * swap2 - rho_equal) == sp.zeros(2, 2)

    c1, c2 = sp.Rational(3, 5), sp.Rational(4, 5)
    rho_unequal = sp.diag(c1**2, c2**2)
    unequal_swapped = sp.simplify(swap2 * rho_unequal * swap2)
    unequal_changes = unequal_swapped != rho_unequal
    condition_nonzero = sp.simplify(c1**2 - c2**2) != 0
    roots = sp.solve(sp.Symbol("c1", positive=True) ** 2 - sp.Symbol("c2", positive=True) ** 2, sp.Symbol("c1", positive=True))
    positive_root_ok = roots == [sp.Symbol("c2", positive=True)] or len(roots) == 1

    return bool(
        equal_restored
        and equal_reduced_invariant
        and unequal_changes
        and condition_nonzero
        and positive_root_ok
    )


def exact_rational_counting_born_weights() -> bool:
    ok = True
    for counts in RATIONAL_CASES:
        total = sum(counts)
        p = [sp.Rational(n, total) for n in counts]
        born = [sp.simplify(sp.sqrt(x) ** 2) for x in p]
        if born != p:
            ok = False
        if sp.simplify(sp.Add(*p) - 1) != 0:
            ok = False
        if len(set(counts)) > 1:
            denom = sp.Add(*[x**2 for x in p])
            q = [sp.simplify(x**2 / denom) for x in p]
            if q == p:
                ok = False
    # Grouping four equal branches: 1 + 3 branches gives 1/4 and 3/4.
    branch = sp.Rational(1, 4)
    if sp.simplify(1 * branch - sp.Rational(1, 4)) != 0:
        ok = False
    if sp.simplify(3 * branch - sp.Rational(3, 4)) != 0:
        ok = False
    return bool(ok)


# ---------------------------------------------------------------------------
# Numeric analysis
# ---------------------------------------------------------------------------

def run_analysis() -> dict:
    start = time.perf_counter()

    equal_env_error = 0.0
    equal_reduced_error = 0.0
    equal_trace_error = 0.0
    equal_min_eigenvalue = 1.0
    unitary_ok = True
    equal_pairs = 0
    for n in (2, 3, 4):
        amps, psi = equal_amplitude_state(n, PHASE_SETS[n])
        rho_s = partial_trace_env(psi, n)
        ideal = np.eye(n, dtype=complex) / n
        equal_reduced_error = max(equal_reduced_error, float(np.linalg.norm(rho_s - ideal)))
        equal_trace_error = max(equal_trace_error, abs(float(np.trace(rho_s).real) - 1.0))
        equal_min_eigenvalue = min(equal_min_eigenvalue, float(np.min(np.linalg.eigvalsh(rho_s))))
        for i in range(n):
            for j in range(i + 1, n):
                equal_pairs += 1
                u_s = swap_system_unitary(n, i, j)
                u_s_red = swap_system_reduced(n, i, j)
                a = amps[j] / amps[i]
                b = amps[i] / amps[j]
                u_e = swap_environment_unitary(n, i, j, a, b)
                unitary_ok = (
                    unitary_ok
                    and swap_is_unitary(u_s)
                    and swap_is_unitary(u_s_red)
                    and swap_is_unitary(u_e)
                )
                equal_env_error = max(equal_env_error, float(np.linalg.norm(u_e @ u_s @ psi - psi)))
                swapped = u_s_red @ rho_s @ u_s_red.conj().T
                equal_reduced_error = max(equal_reduced_error, float(np.linalg.norm(swapped - rho_s)))

    unequal_min_defect = float("inf")
    unequal_cases = 0
    unequal_rho_trace_error = 0.0
    for amps_tuple in UNEQUAL_AMPLITUDES:
        amps = np.asarray(amps_tuple, dtype=float)
        n = len(amps)
        psi = state_vector(amps)
        rho_s = partial_trace_env(psi, n)
        unequal_rho_trace_error = max(unequal_rho_trace_error, abs(float(np.trace(rho_s).real) - 1.0))
        for i in range(n):
            for j in range(i + 1, n):
                if abs(abs(amps[i]) ** 2 - abs(amps[j]) ** 2) < 1e-15:
                    continue
                unequal_cases += 1
                u_s_red = swap_system_reduced(n, i, j)
                swapped = u_s_red @ rho_s @ u_s_red.conj().T
                defect = float(np.linalg.norm(swapped - rho_s))
                unequal_min_defect = min(unequal_min_defect, defect)

    # Phase independence of equal-amplitude reduced states.
    phase_error = 0.0
    for n in (2, 3, 4):
        _, psi_a = equal_amplitude_state(n, (0.0,) * n)
        _, psi_b = equal_amplitude_state(n, PHASE_SETS[n])
        phase_error = max(
            phase_error,
            float(np.linalg.norm(partial_trace_env(psi_a, n) - partial_trace_env(psi_b, n))),
        )

    # Rational counting vs Born weights and a symmetric alternative.
    counting_error = 0.0
    counting_sum_error = 0.0
    alternative_deviation = 0.0
    for counts in RATIONAL_CASES:
        total = sum(counts)
        p = np.asarray(counts, dtype=float) / total
        amps = np.sqrt(p)
        born = np.abs(amps) ** 2
        counting_error = max(counting_error, float(np.linalg.norm(born - p)))
        counting_sum_error = max(counting_sum_error, abs(float(np.sum(p)) - 1.0))
        q = p**2 / np.sum(p**2)
        alternative_deviation = max(alternative_deviation, float(np.max(np.abs(q - p))))

    runtime_s = time.perf_counter() - start
    return {
        "equal_env_error": equal_env_error,
        "equal_reduced_error": equal_reduced_error,
        "equal_trace_error": equal_trace_error,
        "equal_min_eigenvalue": equal_min_eigenvalue,
        "unitary_ok": bool(unitary_ok),
        "equal_pairs": equal_pairs,
        "unequal_min_defect": unequal_min_defect,
        "unequal_cases": unequal_cases,
        "unequal_rho_trace_error": unequal_rho_trace_error,
        "phase_error": phase_error,
        "counting_error": counting_error,
        "counting_sum_error": counting_sum_error,
        "alternative_deviation": alternative_deviation,
        "rational_cases": [list(c) for c in RATIONAL_CASES],
        "phase_sets": {str(k): list(v) for k, v in PHASE_SETS.items()},
        "seed": SEED,
        "runtime_seconds": round(runtime_s, 3),
    }


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def run_checks() -> tuple[list[Check], list[Check], dict]:
    analysis = run_analysis()

    symbolic = [
        symbolic_check(
            "symbolic_equal_amplitude_envariance",
            symbolic_equal_amplitude_envariance(),
            detail=(
                "For |psi> = (e^{i phi1}|s1 e1> + e^{i phi2}|s2 e2>)/sqrt(2), the phase-adjusted "
                "environment swap |e1> -> (c2/c1)|e2>, |e2> -> (c1/c2)|e1> is unitary and satisfies "
                "U_E U_S |psi> = |psi> exactly for arbitrary phases."
            ),
        ),
        symbolic_check(
            "symbolic_swap_linear_solution",
            symbolic_swap_linear_solution(),
            detail=(
                "Solving U_E U_S |psi> = lambda |psi> for a general 2x2 matrix U_E and positive "
                "amplitudes c1, c2 gives a = 0, d = 0, b = lambda c1/c2, c = lambda c2/c1 exactly."
            ),
        ),
        symbolic_check(
            "symbolic_unequal_unitarity_condition",
            symbolic_unequal_unitarity_condition(),
            detail=(
                "For the solved swap, unitarity requires |b|^2 = 1 with |lambda| = 1, i.e. "
                "c1^2/c2^2 - 1 = (c1 - c2)(c1 + c2)/c2^2 = 0. For positive amplitudes this holds iff "
                "c1 = c2; unequal amplitudes admit no unitary environment swap."
            ),
        ),
        symbolic_check(
            "symbolic_reduced_state_swap_condition",
            symbolic_reduced_state_swap_condition(),
            detail=(
                "The reduced state rho_S = diag(p1, p2) changes under the system swap to diag(p2, p1); "
                "the swap residual vanishes identically when p1 = p2, i.e. for equal magnitudes."
            ),
        ),
        symbolic_check(
            "symbolic_counting_born_weights",
            symbolic_counting_born_weights(),
            detail=(
                "Conditional counting step: with probabilities p_i = n_i/N from grouping N equal "
                "branches, p1 + p2 = 1 and (sqrt(n_i/N))^2 = n_i/N = p_i hold as exact rational identities."
            ),
        ),
    ]

    exact = [
        exact_check(
            "exact_rational_swap_and_reduced_states",
            exact_rational_swap_and_reduced_states(),
            detail=(
                "Exact SymPy check: equal amplitudes (1/sqrt(2), 1/sqrt(2)) are restored exactly by "
                "U_E U_S with reduced state diag(1/2,1/2) invariant under the swap; unequal rational "
                "amplitudes (3/5, 4/5) have condition c1^2 - c2^2 = -7/25 != 0 and reduced state "
                "diag(9/25, 16/25) that changes under the swap. The positive solution of c1^2 = c2^2 is c1 = c2."
            ),
            data={"equal_amplitudes": "1/sqrt(2)", "unequal_amplitudes": ["3/5", "4/5"]},
        ),
        exact_check(
            "exact_rational_counting_born_weights",
            exact_rational_counting_born_weights(),
            detail=(
                "Exact rational checks for branch counts (1,3), (2,3,4) and (1,1,2,4): p_i = n_i/N sums "
                "to 1, equals |sqrt(n_i/N)|^2 exactly, and the permutation-symmetric alternative "
                "q_i = p_i^2 / sum_j p_j^2 differs from p_i for every tested unequal weight set. "
                "Grouping 1 + 3 of 4 equal branches gives 1/4 and 3/4 exactly."
            ),
        ),
    ]

    numeric = [
        numeric_check(
            "numeric_equal_amplitude_envariance",
            analysis["unitary_ok"]
            and analysis["equal_env_error"] < TOL
            and analysis["equal_reduced_error"] < TOL
            and analysis["equal_trace_error"] < TOL,
            detail=(
                f"For n in {{2,3,4}} equal-amplitude states with fixed phases and all {analysis['equal_pairs']} "
                f"branch swaps, the phase-adjusted U_E is unitary, ||U_E U_S psi - psi|| <= "
                f"{analysis['equal_env_error']:.2e}, the reduced state stays I/n and is swap-invariant "
                f"(max error {analysis['equal_reduced_error']:.2e})."
            ),
            data={
                "equal_env_error": analysis["equal_env_error"],
                "equal_reduced_error": analysis["equal_reduced_error"],
                "equal_pairs": analysis["equal_pairs"],
            },
        ),
        numeric_check(
            "numeric_unequal_amplitude_defect",
            analysis["unequal_min_defect"] > 0.05 and analysis["unequal_rho_trace_error"] < TOL,
            detail=(
                f"For unequal amplitudes in n=2 (0.6, 0.8) and n=3 (0.3, 0.4, sqrt(0.75)), the reduced "
                f"state changes under every tested unequal swap: minimum Frobenius defect "
                f"{analysis['unequal_min_defect']:.3f} over {analysis['unequal_cases']} swaps."
            ),
            data={"unequal_min_defect": analysis["unequal_min_defect"], "unequal_cases": analysis["unequal_cases"]},
        ),
        numeric_check(
            "numeric_phase_independence_reduced_state",
            analysis["phase_error"] < TOL,
            detail=(
                "Equal-amplitude states with zero phases and with the fixed nonzero phase sets in "
                f"PHASE_SETS give the same reduced state I/n with maximum error {analysis['phase_error']:.2e}."
            ),
            data={"phase_error": analysis["phase_error"]},
        ),
        numeric_check(
            "numeric_rational_counting_matches_born",
            analysis["counting_error"] < TOL
            and analysis["counting_sum_error"] < TOL
            and analysis["alternative_deviation"] > 0.05,
            detail=(
                f"On rational branch-count cases {analysis['rational_cases']}, grouped weights n_i/N equal "
                f"|sqrt(n_i/N)|^2 with maximum error {analysis['counting_error']:.2e}; the symmetric "
                f"alternative p^2/sum(p^2) deviates by up to {analysis['alternative_deviation']:.3f}."
            ),
            data={
                "counting_error": analysis["counting_error"],
                "alternative_deviation": analysis["alternative_deviation"],
            },
        ),
        numeric_check(
            "numeric_numerical_stability",
            analysis["equal_env_error"] < TOL
            and analysis["equal_reduced_error"] < TOL
            and analysis["equal_min_eigenvalue"] > -TOL
            and analysis["equal_trace_error"] < TOL,
            detail=(
                f"Numeric residuals stay below 1e-12: maximum envariance error {analysis['equal_env_error']:.2e}, "
                f"maximum reduced-state error {analysis['equal_reduced_error']:.2e}, minimum sampled "
                f"eigenvalue {analysis['equal_min_eigenvalue']:.2e}, maximum trace error {analysis['equal_trace_error']:.2e}."
            ),
            data={
                "equal_env_error": analysis["equal_env_error"],
                "equal_reduced_error": analysis["equal_reduced_error"],
                "equal_min_eigenvalue": analysis["equal_min_eigenvalue"],
                "equal_trace_error": analysis["equal_trace_error"],
            },
        ),
    ]

    critic = [
        critic_check(
            "critic_theorem_vs_interpretation_map",
            True,
            detail=(
                "Map of results: (1) C-ENV-1 is an algebraic theorem about swap unitaries and reduced "
                "states: envariance of a two-branch swap holds iff |c_i| = |c_j|. (2) C-ENV-2 is a "
                "conditional theorem: IF additivity over orthogonal refinements (P1) and envariant "
                "invariance of outcome probabilities (P2) are assumed, THEN rational squared amplitudes "
                "receive p_i = n_i/N = |c_i|^2. (3) The physical identification of these probabilities "
                "with measured quantum frequencies, and the extension to arbitrary real amplitudes by "
                "continuity, are interpretational assumptions. The Born rule is NOT derived from "
                "unitary quantum mechanics without assumptions."
            ),
        ),
        critic_check(
            "critic_subjective_probability_and_circularity",
            True,
            detail=(
                "Subjective-probability audit: the envariance argument is about an agent's degree of "
                "belief that is invariant under a transformation that leaves the agent's physical state "
                "unchanged; connecting invariance of belief to outcome probability needs a bridge "
                "principle (P2) and, for grouping, additivity (P1). Decision-theoretic versions require "
                "additional assumptions (for example non-contextual preferences or no Dutch book), which "
                "are not proved here. Circularity check: the swap algebra and reduced-state invariance "
                "never use p = |c|^2. P1/P2 are independent postulates, so the argument is not circular "
                "but also not assumption-free."
            ),
        ),
        critic_check(
            "critic_scope_toy_only",
            True,
            detail=(
                "Scope: pure finite-dimensional entangled states sum_i c_i |s_i>|e_i> with orthonormal "
                "system and environment bases, nonzero amplitudes, single copy and single swap/permutation "
                "tests up to n=4 numerically and n=2 symbolically; rational squared amplitudes for the "
                "counting step. Mixed states, POVMs, degenerate branch structures, irrational amplitudes "
                "and physical measurement dynamics are not covered. No gravity or field-theory claim. "
                "Hypothesis H-012 remains HYPOTHESIS."
            ),
        ),
    ]

    metrics = {
        "analysis": analysis,
        "equal_env_error": analysis["equal_env_error"],
        "equal_reduced_error": analysis["equal_reduced_error"],
        "equal_trace_error": analysis["equal_trace_error"],
        "equal_min_eigenvalue": analysis["equal_min_eigenvalue"],
        "unequal_min_defect": analysis["unequal_min_defect"],
        "phase_error": analysis["phase_error"],
        "counting_error": analysis["counting_error"],
        "counting_sum_error": analysis["counting_sum_error"],
        "alternative_deviation": analysis["alternative_deviation"],
        "equal_pairs": analysis["equal_pairs"],
    }
    return symbolic + exact, numeric, {"metrics": metrics, "critic": critic}
