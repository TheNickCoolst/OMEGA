# Research Cycle 0013 - T-010: Origin of quantum probabilities: envariance and the Born rule

- Date (UTC): 2026-12-19T11:58:43+00:00
- Task: T-010 (priority 10)
- Status: **completed**
- Runtime: 0.397 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=346, fallbacks=0
- Report files: theory theories/T-010-origin-of-quantum-probabilities-envariance-and-t.md; dashboard data rebuilt separately
- Next task: T-011 - Dimensionless parameters of the Standard Model: inventory and structural origin (implementation); prompt: `prompts/generated/T-011-dimensionless-parameters-of-the-standard-model-i.md`

## Objective

Formalise the envariance argument for the Born rule in a finite-dimensional toy model and test with symbolic/numeric checks which step is an assumption rather than a theorem.

## Equations

- A state |psi> = sum_i c_i |s_i> |e_i>
- Unitary swap U_E |e_i> = |e_j>, U_S |s_i> = |s_j>
- Envariance: U_S |psi> = |psi> up to phase after tracing out the environment
- Born rule: p_i = |c_i|^2

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-ENV-1: Swap envariance of a finite-dimensional entangled state holds iff the swapped a… | **FORMALLY_VERIFIED** | Exact algebraic statement about swap envariance and reduced-state invariance in a finite-dimensional toy Hilb… | `ffb291ca86a6effb` |
| C-ENV-2: Conditional on additivity over orthogonal refinements and envariant invariance … | **FORMALLY_VERIFIED** | Conditional algebraic theorem: IF P1 and P2 hold THEN rational Born weights follow. P1 and P2 are interpretat… | `1b0b7c1084d8835e` |
| C-ENV-3: Finite-dimensional numerical checks confirm equal-amplitude envariance, unequal… | **NUMERICALLY_SUPPORTED** | Numerical illustration of the algebraic statements for small finite-dimensional toy states and fixed paramete… | `eb3fad95bc243faf` |

### C-ENV-1 - Swap envariance of a finite-dimensional entangled state holds iff the swapped amplitudes have equal magnitude, and only then is the reduced state swap-invariant

**Status:** FORMALLY_VERIFIED

**Statement:** For |psi> = sum_i c_i |s_i>|e_i> with orthonormal system and environment bases and nonzero amplitudes, let U_S swap two system states i, j. Solving U_E U_S |psi> = lambda |psi> for a general environment unitary U_E gives a unique anti-diagonal swap matrix with b = lambda c_i/c_j and c = lambda c_j/c_i. Unitarity requires |c_i| = |c_j|; for positive amplitudes this is c_i = c_j. For equal magnitudes and arbitrary phases the phase-adjusted unitary U_E restores |psi> exactly, and the reduced state rho_S = Tr_E |psi><psi| is invariant under U_S. For unequal magnitudes no unitary environment swap restores |psi> and rho_S = diag(|c_1|^2, |c_2|^2) changes under the swap. Exact rational check: (1/sqrt(2), 1/sqrt(2)) is restored with rho_S = diag(1/2,1/2); (3/5, 4/5) has c_1^2 - c_2^2 = -7/25 != 0 and rho_S = diag(9/25, 16/25) is not swap-invariant.

**Assumptions:** Finite-dimensional pure state |psi> = sum_i c_i |s_i>|e_i> with orthonormal system states |s_i> and orthonormal environment states |e_i>; Nonzero amplitudes c_i (at least for the swapped pair); U_S swaps |s_i> and |s_j> and fixes the other system states; U_E is a unitary on the environment and may carry arbitrary phases; For the two-branch symbolic proof the environment dimension is 2; the reduced-state check is general in the number of branches

**Scope:** Exact algebraic statement about swap envariance and reduced-state invariance in a finite-dimensional toy Hilbert space. It is a theorem about unitaries and density matrices, not a statement about measurement probabilities or the Born rule.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_equal_amplitude_envariance | symbolic | yes | For \|psi> = (e^{i phi1}\|s1 e1> + e^{i phi2}\|s2 e2>)/sqrt(2), the phase-adjusted environment swap \|e1> -> (c2/c1)\|e2>, \|e2> -> (c1/c2)\|e1> is unitary and satisfies U_E U_S \|psi> = \|psi> exactly for arbitrary pha… |
| symbolic_swap_linear_solution | symbolic | yes | Solving U_E U_S \|psi> = lambda \|psi> for a general 2x2 matrix U_E and positive amplitudes c1, c2 gives a = 0, d = 0, b = lambda c1/c2, c = lambda c2/c1 exactly. |
| symbolic_unequal_unitarity_condition | symbolic | yes | For the solved swap, unitarity requires \|b\|^2 = 1 with \|lambda\| = 1, i.e. c1^2/c2^2 - 1 = (c1 - c2)(c1 + c2)/c2^2 = 0. For positive amplitudes this holds iff c1 = c2; unequal amplitudes admit no unitary environment … |
| symbolic_reduced_state_swap_condition | symbolic | yes | The reduced state rho_S = diag(p1, p2) changes under the system swap to diag(p2, p1); the swap residual vanishes identically when p1 = p2, i.e. for equal magnitudes. |
| exact_rational_swap_and_reduced_states | exact | yes | Exact SymPy check: equal amplitudes (1/sqrt(2), 1/sqrt(2)) are restored exactly by U_E U_S with reduced state diag(1/2,1/2) invariant under the swap; unequal rational amplitudes (3/5, 4/5) have condition c1^2 - c2^2 = -… |
| critic_theorem_vs_interpretation_map | critic | yes | Map of results: (1) C-ENV-1 is an algebraic theorem about swap unitaries and reduced states: envariance of a two-branch swap holds iff \|c_i\| = \|c_j\|. (2) C-ENV-2 is a conditional theorem: IF additivity over orthogon… |
| critic_scope_toy_only | critic | yes | Scope: pure finite-dimensional entangled states sum_i c_i \|s_i>\|e_i> with orthonormal system and environment bases, nonzero amplitudes, single copy and single swap/permutation tests up to n=4 numerically and n=2 symbo… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `ffb291ca86a6effb746e3469381c3c252b3d0ac456b85d5f75765db5f58cc03c`

### C-ENV-2 - Conditional on additivity over orthogonal refinements and envariant invariance of outcome probabilities, envariance fixes rational Born weights p_i = |c_i|^2

**Status:** FORMALLY_VERIFIED

**Statement:** Assume (P1) additivity: the probability of an outcome that is a union of orthogonal fine-grained branches equals the sum of the branch probabilities, and (P2) envariant invariance: an envariant swap of the system does not change outcome probabilities. For N equal-amplitude fine-grained branches, (P2) makes all branch probabilities equal and normalisation gives 1/N each. Grouping n_i branches for outcome i with |c_i|^2 = n_i/N and sum_i n_i = N gives p_i = n_i/N = |c_i|^2 by (P1). The symbolic and exact rational checks verify this for branch counts (1,3), (2,3,4) and (1,1,2,4). A permutation-symmetric alternative q_i = p_i^2 / sum_j p_j^2 is compatible with equal-branch symmetry but fails grouping additivity: for (1/4, 3/4) it gives (1/10, 9/10) instead of (1/4, 3/4).

**Assumptions:** P1 (additivity): probabilities of mutually exclusive orthogonal outcomes add; P2 (envariant invariance): envariant transformations of the system leave outcome probabilities unchanged; Normalisation: probabilities of an exhaustive orthogonal outcome set sum to 1; Rational squared amplitudes |c_i|^2 = n_i/N with positive integers n_i, N; continuous extension to arbitrary real amplitudes is not proved here; Finite-dimensional pure entangled state as in C-ENV-1

**Scope:** Conditional algebraic theorem: IF P1 and P2 hold THEN rational Born weights follow. P1 and P2 are interpretational postulates about probability, not theorems of unitary quantum mechanics. The physical Born-rule claim and the continuity extension remain HYPOTHESIS H-012.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_counting_born_weights | symbolic | yes | Conditional counting step: with probabilities p_i = n_i/N from grouping N equal branches, p1 + p2 = 1 and (sqrt(n_i/N))^2 = n_i/N = p_i hold as exact rational identities. |
| exact_rational_counting_born_weights | exact | yes | Exact rational checks for branch counts (1,3), (2,3,4) and (1,1,2,4): p_i = n_i/N sums to 1, equals \|sqrt(n_i/N)\|^2 exactly, and the permutation-symmetric alternative q_i = p_i^2 / sum_j p_j^2 differs from p_i for eve… |
| critic_theorem_vs_interpretation_map | critic | yes | Map of results: (1) C-ENV-1 is an algebraic theorem about swap unitaries and reduced states: envariance of a two-branch swap holds iff \|c_i\| = \|c_j\|. (2) C-ENV-2 is a conditional theorem: IF additivity over orthogon… |
| critic_subjective_probability_and_circularity | critic | yes | Subjective-probability audit: the envariance argument is about an agent's degree of belief that is invariant under a transformation that leaves the agent's physical state unchanged; connecting invariance of belief to ou… |
| critic_scope_toy_only | critic | yes | Scope: pure finite-dimensional entangled states sum_i c_i \|s_i>\|e_i> with orthonormal system and environment bases, nonzero amplitudes, single copy and single swap/permutation tests up to n=4 numerically and n=2 symbo… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `1b0b7c1084d8835e62be8e840379b1efe7579a8ebaf0a23ac3cb5d4950f7091e`

### C-ENV-3 - Finite-dimensional numerical checks confirm equal-amplitude envariance, unequal-amplitude defects and rational counting

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For n in {2,3,4} equal-amplitude states with fixed phases and all 10 tested branch swaps, the phase-adjusted U_E is unitary and ||U_E U_S psi - psi|| <= 1.69e-16; the reduced state equals I/n with maximum error 1.67e-16 and is swap-invariant. For unequal positive amplitudes in n=2 and n=3, every tested unequal swap changes the reduced state with minimum Frobenius defect 0.099 over 4 swaps. Equal-amplitude reduced states with different phase sets agree to 5.55e-17. On rational branch counts [[1, 3], [2, 3, 4], [1, 1, 2, 4]], grouped weights n_i/N equal |sqrt(n_i/N)|^2 to 1.18e-16, while the symmetric alternative p^2/sum(p^2) deviates by up to 0.227.

**Assumptions:** Numerical finite-dimensional states with n in {2,3,4}, fixed deterministic phase sets PHASE_SETS and fixed unequal amplitude tuples; All swaps of branch pairs are tested for equal amplitudes; for unequal amplitudes all pairs with different squared magnitudes are tested; Rational branch counts (1,3), (2,3,4) and (1,1,2,4) with squared amplitudes exactly n_i/N in floating point

**Scope:** Numerical illustration of the algebraic statements for small finite-dimensional toy states and fixed parameters. It does not test physical measurement statistics and makes no claim that the Born rule is derived without assumptions.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_equal_amplitude_envariance | numeric | yes | For n in {2,3,4} equal-amplitude states with fixed phases and all 10 branch swaps, the phase-adjusted U_E is unitary, \|\|U_E U_S psi - psi\|\| <= 1.69e-16, the reduced state stays I/n and is swap-invariant (max error 1… |
| numeric_unequal_amplitude_defect | numeric | yes | For unequal amplitudes in n=2 (0.6, 0.8) and n=3 (0.3, 0.4, sqrt(0.75)), the reduced state changes under every tested unequal swap: minimum Frobenius defect 0.099 over 4 swaps. |
| numeric_phase_independence_reduced_state | numeric | yes | Equal-amplitude states with zero phases and with the fixed nonzero phase sets in PHASE_SETS give the same reduced state I/n with maximum error 5.55e-17. |
| numeric_rational_counting_matches_born | numeric | yes | On rational branch-count cases [[1, 3], [2, 3, 4], [1, 1, 2, 4]], grouped weights n_i/N equal \|sqrt(n_i/N)\|^2 with maximum error 1.18e-16; the symmetric alternative p^2/sum(p^2) deviates by up to 0.227. |
| numeric_numerical_stability | numeric | yes | Numeric residuals stay below 1e-12: maximum envariance error 1.69e-16, maximum reduced-state error 1.67e-16, minimum sampled eigenvalue 2.50e-01, maximum trace error 2.22e-16. |
| critic_theorem_vs_interpretation_map | critic | yes | Map of results: (1) C-ENV-1 is an algebraic theorem about swap unitaries and reduced states: envariance of a two-branch swap holds iff \|c_i\| = \|c_j\|. (2) C-ENV-2 is a conditional theorem: IF additivity over orthogon… |
| critic_subjective_probability_and_circularity | critic | yes | Subjective-probability audit: the envariance argument is about an agent's degree of belief that is invariant under a transformation that leaves the agent's physical state unchanged; connecting invariance of belief to ou… |
| critic_scope_toy_only | critic | yes | Scope: pure finite-dimensional entangled states sum_i c_i \|s_i>\|e_i> with orthonormal system and environment bases, nonzero amplitudes, single copy and single swap/permutation tests up to n=4 numerically and n=2 symbo… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `eb3fad95bc243faf82c9a836fa63f1aa2df13aa6dcea7b92931d86e9dcb8f5cc`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-ENV-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-ENV-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-ENV-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 346
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- A state |psi> = sum_i c_i |s_i> |e_i>
- Unitary swap U_E |e_i> = |e_j>, U_S |s_i> = |s_j>
- Envariance: U_S |psi> = |psi> up to phase after tracing out the environment
- Born rule: p_i = |c_i|^2
- Envariance plus the swap symmetry of entangled states singles out the Born rule as the unique probability assignment.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 3
- Issues: none

## Theoretical Physics review

- Claims checked: 3
- Issues: ['C-ENV-1: no hypothesis id linked', 'C-ENV-2: no hypothesis id linked', 'C-ENV-3: no hypothesis id linked']

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.334 s; max RSS: 137984 KB
- Notes: within targets: runtime 0.33s, max RSS 137984 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Compare envariance-based probability arguments with decision-theoretic derivations (Deutsch-Wallace) under explicit assumption lists.
- Extend finite-dimensional envariance checks to mixed states and POVM elements as a separate task.

## Resource usage

- Daily cycles: 1/12 (remaining today: 11)
- Runtime today: 0.397 s
- LLM calls/tokens today: 1/346

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-010
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
