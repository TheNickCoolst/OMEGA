# Research Cycle 0011 - T-009: Entanglement first law in a finite-dimensional toy model

- Date (UTC): 2026-12-18T17:05:43+00:00
- Task: T-009 (priority 9)
- Status: **completed**
- Runtime: 0.621 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=356, fallbacks=0
- Report files: theory theories/T-009-entanglement-first-law-in-a-finite-dimensional-t.md; dashboard data rebuilt separately
- Next task: T-010 - Origin of quantum probabilities: envariance and the Born rule (implementation); prompt: `prompts/generated/T-010-origin-of-quantum-probabilities-envariance-and-t.md`

## Objective

Verify the first law of entanglement entropy delta S_A = delta <K_A> for small perturbations of a thermal state in a finite-dimensional bipartite quantum system, and map the regime where the linear relation fails.

## Equations

- rho_AB = exp(-beta H_AB) / Z
- S_A = -Tr rho_A ln rho_A
- K_A = -ln rho_A (modular Hamiltonian), delta S_A = delta <K_A> to first order
- Second-order remainder controlled by relative entropy S(delta rho || rho) >= 0

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-ENT-1: Entanglement first law holds to first order for small perturbations of canonica… | **NUMERICALLY_SUPPORTED** | Numerical statement about finite-dimensional toy systems, fixed Hamiltonians and fixed perturbation direction… | `daa8ec112d91c9c4` |
| C-ENT-2: The entanglement first-law remainder equals minus the relative entropy, scales … | **NUMERICALLY_SUPPORTED** | Numerical statement for the tested finite-dimensional toy models, perturbation directions and amplitude grids… | `86776e81d11a300d` |
| C-ENT-3: The remainder-relative-entropy identity and the diagonal 2x2 thermal first law … | **FORMALLY_VERIFIED** | Exact algebraic statements for the diagonal two-level identity, the diagonal 2x2 thermal temperature-derivati… | `414bc60cefcdf037` |

### C-ENT-1 - Entanglement first law holds to first order for small perturbations of canonical thermal states in 2x2 and 2x3 toy systems

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For the bipartite finite-dimensional systems with dim A=2, dim B in {2,3} and fixed canonical thermal reference states rho_AB = exp(-beta H_AB)/Z (beta=1), the entanglement entropy change Delta S_A and the modular energy change Delta <K_A> = Tr[(rho_A(eps)-rho_A) K_A] with K_A = -ln rho_A agree to first order in the perturbation amplitude eps for all six tested curves: Hamiltonian perturbations H + eps V (two directions) and affine state mixing (1-eps) rho + eps sigma. With central-difference step 1e-5 the maximum relative mismatch |dS/deps - d<K>/deps| / max(|dS/deps|, |d<K>/deps|) is 4.85e-10 (threshold 1e-4).

**Assumptions:** Finite-dimensional toy systems: A is a qubit (dim 2), B is a qubit or qutrit (dim 2 or 3); Canonical thermal reference state rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed real symmetric Hamiltonians H_AB given in physics/entanglement_first_law.py; Perturbation families: H_AB + eps V for two fixed directions V (eps > 0), and rho(eps) = (1-eps) rho_ref + eps sigma with sigma = exp(-beta(H+1.5 V1))/Z (0 <= eps <= 1); Modular Hamiltonian K_A = -ln rho_A is evaluated once in the unperturbed reference state and held fixed while rho_A is perturbed; Derivative at eps=0 estimated by central finite differences with step 1e-5

**Scope:** Numerical statement about finite-dimensional toy systems, fixed Hamiltonians and fixed perturbation directions at the tested amplitude range. It is not a general proof for arbitrary states or perturbations and makes no holographic or gravitational claim.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_thermal_reference_states | numeric | yes | Reference and perturbed reduced states for 2x2 and 2x3 are Hermitian, trace-normalised (max trace error 6.66e-16) and positive (minimum eigenvalue -1.21e-04 tolerance). |
| numeric_first_law_small_perturbation | numeric | yes | Across 6 curves (2x2 and 2x3; Hamiltonian directions v1, v2 and affine mixing), central-difference derivatives at zero amplitude satisfy dS/deps = d<K>/deps with maximum relative mismatch 4.85e-10 (threshold 1e-04) and … |
| numeric_numerical_stability | numeric | yes | Eigendecomposition residuals stay far below 1e-10: maximum identity error 1.67e-16, maximum trace error 6.66e-16, minimum eigenvalue 1.21e-04. |
| critic_scope_toy_only | critic | yes | Scope: finite-dimensional toy systems (dim A=2, dim B=2 and 3) in a canonical thermal state rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed Hamiltonians/perturbations; affine mixing uses states of the same finite syste… |
| critic_assumptions_and_H008 | critic | yes | Assumptions: full-rank reference reduced state so K_A = -ln rho_A exists; fixed reference K_A held constant while the state is perturbed; small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; failure threshold D/\|Delta<K>\| >… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `daa8ec112d91c9c4ecc396607777ff2f86b135fe60658e258ea524b9f1d36f6c`

### C-ENT-2 - The entanglement first-law remainder equals minus the relative entropy, scales quadratically, and leaves the linear regime at mapped finite amplitudes

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For the same six toy-model curves, the remainder Delta S_A - Delta <K_A> equals the negative quantum relative entropy -S(rho_A(eps)||rho_A) on all sampled amplitudes with maximum identity error 1.67e-16 and is non-positive. Over eps in [0.0001, 0.0003, 0.001, 0.003] the log-log fits of |remainder| give exponents between 2.000 and 2.000 (consistent with 2). With the pre-declared failure criterion S(rho_A(eps)||rho_A) / |Delta <K_A>| >= 10%, every curve leaves the linear regime: the first crossing amplitudes lie between 0.03 and 0.3 (largest relative deviation at eps=1: 9.94 for 2x3/affine/mix_v1). Numerically the eigendecomposition residuals stay below 1e-10 (minimum eigenvalue 1.21e-04).

**Assumptions:** Same finite-dimensional toy systems, canonical thermal states and perturbation families as C-ENT-1; Identity Delta S_A - Delta <K_A> = -S(rho_A(eps)||rho_A) uses a full-rank reference reduced state and the fixed modular Hamiltonian K_A = -ln rho_A; Quadratic scaling tested on the pre-declared small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; acceptance range for the log-log exponent is [1.8, 2.2]; Failure regime criterion: relative deviation S(rho_A(eps)||rho_A) / |Delta <K_A>| >= 0.10 on a pre-declared scan grid (Hamiltonian eps in [1e-4, 20], affine eps in [1e-4, 1])

**Scope:** Numerical statement for the tested finite-dimensional toy models, perturbation directions and amplitude grids. The failure amplitudes are model-dependent O(0.1) values, not universal constants, and no claim about gravity or continuum field theory is made.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_thermal_reference_states | numeric | yes | Reference and perturbed reduced states for 2x2 and 2x3 are Hermitian, trace-normalised (max trace error 6.66e-16) and positive (minimum eigenvalue -1.21e-04 tolerance). |
| numeric_remainder_equals_minus_relative_entropy | numeric | yes | The numerical identity remainder = Delta S_A - Delta <K_A> = -S(rho_A'\|\|rho_A) holds on all sampled amplitudes with maximum error 1.67e-16 (threshold 1e-10); the remainder is non-positive within tolerance on every cur… |
| numeric_quadratic_remainder_scaling | numeric | yes | Log-log fits of \|remainder\| over amplitudes [0.0001, 0.0003, 0.001, 0.003] give exponents between 2.000 and 2.000 (acceptance [1.8, 2.2]), consistent with the quadratic second-order remainder S(rho_A'\|\|rho_A) >= 0. |
| numeric_failure_regime_map | numeric | yes | With the pre-declared failure criterion D/\|Delta <K_A>\| >= 10%, every curve leaves the linear regime: crossing amplitudes lie between 0.03 and 0.3 across the 2x2/2x3 systems and the Hamiltonian/affine families; the li… |
| numeric_numerical_stability | numeric | yes | Eigendecomposition residuals stay far below 1e-10: maximum identity error 1.67e-16, maximum trace error 6.66e-16, minimum eigenvalue 1.21e-04. |
| critic_scope_toy_only | critic | yes | Scope: finite-dimensional toy systems (dim A=2, dim B=2 and 3) in a canonical thermal state rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed Hamiltonians/perturbations; affine mixing uses states of the same finite syste… |
| critic_assumptions_and_H008 | critic | yes | Assumptions: full-rank reference reduced state so K_A = -ln rho_A exists; fixed reference K_A held constant while the state is perturbed; small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; failure threshold D/\|Delta<K>\| >… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `86776e81d11a300d3501b8a2475093b9accc73c0f081574fea3468df9fd42700`

### C-ENT-3 - The remainder-relative-entropy identity and the diagonal 2x2 thermal first law hold exactly, and the 2x2/2x3 rational thermal marginals are exact

**Status:** FORMALLY_VERIFIED

**Statement:** Symbolically, for a diagonal two-level reference state with eigenvalues (l, 1-l) and perturbed state with eigenvalues (m, 1-m), the expression Delta S_A - Delta <K_A> + S(rho'||rho) simplifies exactly to 0, so the remainder equals minus the relative entropy. For the exact diagonal 2x2 bipartite thermal family H = diag(0,1,2,3), the derivative at beta0 of S_A(beta) minus the derivative of <K_A(beta0)>_rho(beta) simplifies exactly to 0. At beta = ln 2, the exact rational partition functions and reduced marginals are Z = 15/8, rho_A = diag(4/5, 1/5) for 2x2 and Z = 63/32, rho_A = diag(8/9, 1/9) for 2x3.

**Assumptions:** Diagonal (commuting) states for the symbolic identities; positive eigenvalues so logarithms exist; Exact diagonal 2x2 bipartite Hamiltonian H = diag(0,1,2,3) with subsystem A the first qubit factor; Exact rational evaluation at beta = ln 2 for diagonal H = diag(0..d-1) with d = dim A * dim B

**Scope:** Exact algebraic statements for the diagonal two-level identity, the diagonal 2x2 thermal temperature-derivative family and the rational thermal marginals. They do not prove the first law for arbitrary non-diagonal finite-dimensional states, which remains covered only numerically by C-ENT-1 and C-ENT-2.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_remainder_equals_minus_relative_entropy | symbolic | yes | For diagonal two-level reference eigenvalues l and perturbed eigenvalues m (normalised, l2=1-l1, m2=1-m1): Delta S_A - Delta <K_A> + S(rho'\|\|rho) simplifies to 0, so the remainder equals minus the quantum relative ent… |
| symbolic_thermal_first_law_2x2 | symbolic | yes | Exact diagonal 2x2 bipartite thermal state with H = diag(0,1,2,3): the derivative at beta0 of S_A(beta) minus the derivative of <K_A(beta0)>_rho(beta) simplifies to 0, i.e. the first-order entanglement first law holds i… |
| exact_rational_thermal_2x2_and_2x3 | exact | yes | Exact SymPy rational thermodynamics at beta=ln 2 for diagonal H=diag(0..d-1): 2x2 has Z=15/8 and reduced state diag(4/5, 1/5); 2x3 has Z=63/32 and reduced state diag(8/9, 1/9). Normalisation and partial-trace marginals … |
| critic_scope_toy_only | critic | yes | Scope: finite-dimensional toy systems (dim A=2, dim B=2 and 3) in a canonical thermal state rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed Hamiltonians/perturbations; affine mixing uses states of the same finite syste… |
| critic_assumptions_and_H008 | critic | yes | Assumptions: full-rank reference reduced state so K_A = -ln rho_A exists; fixed reference K_A held constant while the state is perturbed; small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; failure threshold D/\|Delta<K>\| >… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `414bc60cefcdf0374ebf77f43c57ba2151f720e7861ffeaa5727c107512d1bef`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-ENT-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-ENT-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-ENT-3 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 356
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- rho_AB = exp(-beta H_AB) / Z
- S_A = -Tr rho_A ln rho_A
- K_A = -ln rho_A (modular Hamiltonian), delta S_A = delta <K_A> to first order
- Second-order remainder controlled by relative entropy S(delta rho || rho) >= 0
- For small non-equilibrium perturbations, the entanglement entropy change of a subsystem equals the change of its modular energy.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 4
- Issues: none

## Theoretical Physics review

- Claims checked: 3
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.526 s; max RSS: 125816 KB
- Notes: within targets: runtime 0.53s, max RSS 125816 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Test the entanglement first law for non-thermal reference states and subsystem algebras in finite dimensions.
- Keep the connection to H-008 (entanglement geometry) as a hypothesis; no gravitational claim without a separate construction.

## Resource usage

- Daily cycles: 11/12 (remaining today: 1)
- Runtime today: 19.776 s
- LLM calls/tokens today: 9/2608

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-009
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
