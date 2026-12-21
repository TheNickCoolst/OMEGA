# Research Cycle 0020 - T-016: Greybody-suppressed emission control and tripartite information in the toy Page model

- Date (UTC): 2026-12-20T23:25:32+00:00
- Task: T-016 (priority 16)
- Status: **completed**
- Runtime: 20.309 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=530, fallbacks=0
- Report files: theory theories/T-016-greybody-inspired-partial-mixing-emission-contro.md; dashboard data rebuilt separately
- Next task: T-017 - Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model (implementation); prompt: `prompts/generated/T-017-larger-n-greybody-inspired-emission-and-four-par.md`

## Objective

Extend the random-unitary Page-curve toy program with a greybody-inspired partial-mixing emission control (explicit toy suppression probability, not a physical greybody factor) and tripartite-information diagnostics for black hole and radiation subsystems at N=64..512, keeping every claim strictly within the toy model and zero-cost limits.

## Equations

- Toy greybody-suppressed step: with probability p_mix the full Haar-random unitary U_k on B_{k-1} is applied, otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k} is applied; p_mix in (0,1] is a declared toy parameter, not a physical greybody factor
- S_R(k; p_mix) and central Page deficit versus p_mix at fixed N, compared with full mixing p_mix=1 and the fixed-partition p_mix=0 control
- Tripartite information I_3(A:B:C) = I(A:B) + I(A:C) - I(A:BC) for complementary radiation subsets A, B and the remaining black hole C, computed from exact or Lanczos reduced-state entropies
- Global state remains pure for every step (unitary), so all entropy identities are checked on finite-dimensional density matrices with fixed seeds

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-9: Greybody-inspired partial mixing reduces the toy radiation entropy monotonicall… | **NUMERICALLY_SUPPORTED** | Numerical toy-model statement for the tested finite-dimensional unitary model at N=16..256 and the declared p… | `058a5c7abcfe7c8c` |
| C-PAGE-10: Tripartite information vanishes in the pure toy state while nonzero radiation-b… | **NUMERICALLY_SUPPORTED** | Numerical toy-model statement for the pure finite-dimensional random-unitary model at N=64..512 (d=2, K=6..9)… | `3f0fb13e12973a3b` |

### C-PAGE-9 - Greybody-inspired partial mixing reduces the toy radiation entropy monotonically with p_mix while preserving purity

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional toy model at K=6,8 (N=64,256, d=2) with 64 fixed seeds, each step applies the full Haar-random unitary on B_{k-1} with probability p_mix and the fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise, using p_mix in [1.0, 0.75, 0.5, 0.25, 0.0]. The seed-averaged central radiation entropy decreases strictly as p_mix decreases: K=6 (N=64): 1.5803 -> 1.4515 -> 1.1580 -> 0.7384 -> 0.0000; K=8 (N=256): 2.2734 -> 2.1202 -> 1.8988 -> 1.2296 -> 0.0000 (p_mix order 1.00, 0.75, 0.50, 0.25, 0.00), with every adjacent drop positive and at least 2.5 combined standard errors. At p_mix=0.5, K=6 (N=64): p_mix=0.5 gives S_central=1.1580+-0.0682; K=8 (N=256): p_mix=0.5 gives S_central=1.8988+-0.0624; both values are below the p_mix=1 central entropies and above the zero-entropy p_mix=0 control. The observed central deficit (Schmidt bound minus central mean entropy) therefore grows as mixing is suppressed, while at p_mix=1 the greybody ensemble reproduces the Page turnover (all 64 seeds turn over at a central step at K=6,8) and the exact finite-size Page deficit reference to within residual magnitudes <= 0.0083. All trajectories in every p_mix row stay exactly unitary and pure: maximum unitarity error <= 1e-12, maximum state-norm error <= 1e-12, maximum reduced trace or purity-identity error <= 1e-10, final entropy <= 1e-10 and final purity equal to 1 to <= 1e-10; at p_mix=0 the radiation entropy curve is zero to numerical precision. Matrix-free greybody entropies agree with explicit dense step operators and dense reduced-state entropies for K=4..7 (N=16..128), p_mix in [1.0, 0.5, 0.25] and 16 fixed seeds (max difference <= 1e-10); a deterministic rerun matches all curves, central means, standard errors and mixing counts to <= 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement; p_mix is a declared toy mixing probability, not a physical greybody factor.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2, K=6,8 (N=64,256) for the p_mix grid and K=4..7 (N=16..128) for dense cross-checks; initial state |0...0> on B_0 with radiation empty; At each step k=1..K, B_{{k-1}}=B_k (x) E_k with dim E_k=2; from the fixed seed a uniform draw u in [0,1) selects the step kernel: if u < p_mix apply a Haar-random unitary U_k on B_{{k-1}}, otherwise apply the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; Fixed seeds are 20261220..20261283 (64 seeds); mean and standard error use sample standard deviation with ddof=1; p_mix grid is [1.0, 0.75, 0.5, 0.25, 0.0]; p_mix is a declared toy mixing probability in [0,1]; p_mix=1 is the full random-unitary model with an extra branch draw, p_mix=0 is the fixed-partition unitary control, and intermediate p_mix interpolates between them; State updates are matrix-free on psi_k of shape (dim B_k, dim R_k); reduced-state entropy and purity use full-basis Lanczos tridiagonalization of rho_B and rho_R with deterministic random starts and tolerance 1e-12; Dense cross-check uses explicit Kronecker step operators and dense reduced-state diagonalization on the same seeded RNG stream for K=4..7 (N=16..128), p_mix in {1.0, 0.5, 0.25} and 16 seeds; Predeclared thresholds: adjacent central-entropy drop >= 2.5 combined standard errors, relative SEM <= 15% for p_mix > 0, error tolerances <= 1e-10 (unitarity <= 1e-12), dense/Lanczos difference <= 1e-10

**Scope:** Numerical toy-model statement for the tested finite-dimensional unitary model at N=16..256 and the declared p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody emission spectrum, Hawking rate or semiclassical calculation. The monotone decrease of the seed-averaged central toy entropy with p_mix is a finite-size numerical observation at N=64,256 and makes no continuum, quantum-gravity or information-paradox claim. H-026 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_greybody_dense_crosscheck | numeric | yes | The greybody-inspired control kernels are cross-checked against explicit dense step operators and dense reduced-state entropies for K=[4, 5, 6, 7] (N=16,32,64,128), p_mix=[1.0, 0.5, 0.25] and 16 fixed seeds on both rho_… |
| numeric_greybody_monotone_deficit | numeric | yes | Greybody-inspired partial mixing decreases the central seed-averaged radiation entropy monotonically as p_mix decreases over [1.0, 0.75, 0.5, 0.25, 0.0] at fixed N, for K=[6, 8] and 64 fixed seeds: K=6 (N=64): S_central… |
| numeric_greybody_purity_unitarity | numeric | yes | Over K=[6, 8], p_mix=[1.0, 0.75, 0.5, 0.25, 0.0] and 64 fixed seeds, every trajectory uses exactly unitary controlled step kernels: maximum unitarity error <= 1e-12, maximum norm error <= 1e-12, maximum rho_B-rho_R entr… |
| numeric_greybody_standard_errors | numeric | yes | Seed-averaged central entropies and standard errors over 64 fixed seeds (relative standard error of the central mean <= 15% for p_mix > 0, and exactly zero at p_mix=0): K=6 (N=64): p=1.00: 1.5803+-0.0080 (relative 0.5%)… |
| numeric_greybody_deterministic_rerun | numeric | yes | Independent deterministic rerun of the greybody ensemble over 64 fixed seeds gives identical mean curves, central entropies, standard errors and mean mixing counts: maximum absolute difference <= 1e-12 for each quantity. |
| critic_greybody_scope | critic | yes | p_mix in [0,1] is a declared toy mixing probability in a finite-dimensional unitary toy model. With probability p_mix a Haar-random unitary acts on the current black-hole factor B_{k-1}; otherwise a diagonal fixed-parti… |
| critic_greybody_purity_scope | critic | yes | Both greybody branches are exactly unitary, so the global state remains pure and the radiation entropy stays bounded by the Schmidt/Page bound at every step. The reduction in central entropy as p_mix decreases is theref… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `058a5c7abcfe7c8c4b6e43dae5be61ff1c06a2884f31bea8639a898a1e84af6d`

### C-PAGE-10 - Tripartite information vanishes in the pure toy state while nonzero radiation-black-hole mutual informations satisfy exact identities

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the pure-state random-unitary toy model at K=6..9 (N=64,128,256,512, d=2) with 64 fixed seeds and even steps k=2,4,..., split the radiation into A (earliest k/2 radiation qubits), B (latest k/2 radiation qubits) and let C be the remaining black hole. For every seed and step the complement identities S_AB=S_C, S_AC=S_B, S_BC=S_A and S_ABC=0 hold: maximum complement-identity error <= 1e-10, reduced-state trace/hermiticity errors <= 1e-10, and subadditivity and Araki-Lieb violations <= 1e-10. Consequently the tripartite information I3=I(A:B)+I(A:C)-I(A:BC) has maximum absolute value <= 1e-10 over all rows (14 K-step rows times 64 seeds). The seed-averaged components are nonzero at k>=4: K=6 k=4: I(A:B)=1.2731+-0.0084, I(A:C)=1.2539+-0.0093, I(A:BC)=2.5270; K=6 k=6: I(A:B)=3.1699+-0.0144, I(A:C)=0 (dim C=1), I(A:BC)=3.1699; K=7 k=4: I(A:B)=0.8209+-0.0044, I(A:C)=1.8315+-0.0052, I(A:BC)=2.6524; K=7 k=6: I(A:B)=2.9788+-0.0082, I(A:C)=0.6739+-0.0052, I(A:BC)=3.6528; K=8 k=4: I(A:B)=0.4427+-0.0045, I(A:C)=2.2737+-0.0045, I(A:BC)=2.7164; K=8 k=6: I(A:B)=2.5554+-0.0042, I(A:C)=1.3587+-0.0029, I(A:BC)=3.9141; K=8 k=8: I(A:B)=4.5431+-0.0088, I(A:C)=0 (dim C=1), I(A:BC)=4.5431; K=9 k=4: I(A:B)=0.2179+-0.0025, I(A:C)=2.5258+-0.0026, I(A:BC)=2.7438; K=9 k=6: I(A:B)=2.0197+-0.0021, I(A:C)=2.0173+-0.0022, I(A:BC)=4.0370; K=9 k=8: I(A:B)=4.3605+-0.0041, I(A:C)=0.6895+-0.0025, I(A:BC)=5.0500. For every row with k>=4, I(A:B) has mean >= 0.1 with relative standard error <= 10%, and for k<K both I(A:B) and I(A:C) meet the same signal threshold; at k=K the remaining black hole has dimension 1 so I(A:C)=0 identically and the positive components still cancel in I3. Pairwise Lanczos reduced-state entropies agree with dense diagonalization of the same reduced matrices to <= 1e-10 on all rows, and a deterministic rerun reproduces every mean and standard error to <= 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement about exact pure-state entropy identities and measured seed-averaged mutual informations; the vanishing of I3 is an exact consequence of global purity, not a dynamical or physical result.

**Assumptions:** Finite-dimensional random-unitary toy model with N=d^K, d=2 and K=6,7,8,9 (N=64..512); initial state |0...0> on B_0 with radiation empty; At each step k, Haar-random independent unitaries act on B_{{k-1}}; after k steps the pure global state lives on A (x) B (x) C where A=E_1..E_{k/2}, B=E_{k/2+1}..E_k and C=B_k with dim C=2^{K-k}; Even steps k=2,4,... up to K are analyzed for 64 fixed seeds 20261220..20261283; entropy statistics use sample standard deviation with ddof=1; Reduced density matrices rho_A, rho_B, rho_C, rho_AB, rho_AC and rho_BC are built by partial traces of the pure global state at each step; A and B have k/2 qubits each and C has K-k qubits; Each reduced-state entropy is computed by full-basis Lanczos diagonalization of the small reduced matrix and cross-checked against dense diagonalization on the same matrix; no global N x N density matrix is formed; Definitions: I(A:B)=S_A+S_B-S_AB, I(A:C)=S_A+S_C-S_AC, I(A:BC)=S_A+S_BC-S_ABC with S_ABC=0 for the pure global state, I3=I(A:B)+I(A:C)-I(A:BC); Predeclared thresholds: exact identity and I3 errors <= 1e-10, Lanczos/dense entropy difference <= 1e-10, signal mean >= 0.1 with relative SEM <= 10% at k>=4 (k=2 reported in data only)

**Scope:** Numerical toy-model statement for the pure finite-dimensional random-unitary model at N=64..512 (d=2, K=6..9) with 64 fixed seeds only. The identities S_AB=S_C, S_AC=S_B, S_BC=S_A and I3=0 follow mathematically from global purity of the toy state A (x) B (x) C; the measured seed-averaged mutual informations confirm that the correlations are nonzero. No physical Hawking radiation, greybody suppression, black-hole geometry, quantum-gravity or information-paradox claim is made. H-027 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_tripartite_identities | numeric | yes | Tripartite diagnostics for K=[6, 7, 8, 9] (N=64,128,256,512), even steps k=2,4,..., and 64 fixed seeds with A=earliest k/2 radiation qubits, B=latest k/2 radiation qubits and C=remaining black hole. For the pure global … |
| numeric_tripartite_signal | numeric | yes | Nonzero seed-averaged signal over 64 fixed seeds at K=[6, 7, 8, 9] and steps k>=4 (all quantities are toy-model entropy combinations): K=6 k=4: I(A:B)=1.2731+-0.0084, I(A:C)=1.2539+-0.0093, I(A:BC)=2.5270; K=6 k=6: I(A:… |
| numeric_tripartite_deterministic_rerun | numeric | yes | Independent deterministic rerun of the tripartite ensemble over 64 fixed seeds at K=[6, 7, 8, 9] reproduces every seed-averaged entropy, mutual information, tripartite information, and standard error: maximum absolute d… |
| critic_tripartite_scope | critic | yes | The tripartite split A\|B\|C covers the full pure toy state A (x) B (x) C at even steps k, with A the earliest k/2 radiation qubits, B the latest k/2 radiation qubits and C the remaining black hole. Vanishing I3(A:B:C) … |
| critic_tripartite_dense_pairs | critic | yes | Reduced matrices for A, B, C, AB, AC and BC are built directly from the pure global state by partial traces and diagonalized with pairwise Lanczos and dense routines on the same matrices. This avoids the global 2^K x 2^… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `3f0fb13e12973a3bd73965cac306ea509f2aa571dba3e8a1e6f1c78721224420`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-9 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-10 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 530
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Toy greybody-suppressed step: with probability p_mix the full Haar-random unitary U_k on B_{k-1} is applied, otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k} is applied; p_mix in (0,1] is a declared toy parameter, not a physical greybody factor
- S_R(k; p_mix) and central Page deficit versus p_mix at fixed N, compared with full mixing p_mix=1 and the fixed-partition p_mix=0 control
- Tripartite information I_3(A:B:C) = I(A:B) + I(A:C) - I(A:BC) for complementary radiation subsets A, B and the remaining black hole C, computed from exact or Lanczos reduced-state entropies
- Global state remains pure for every step (unitary), so all entropy identities are checked on finite-dimensional density matrices with fixed seeds
- A greybody-inspired partial-mixing toy emission control reduces radiation entanglement relative to full Haar mixing while keeping global purity, and tripartite information separates the toy radiation structure from product controls.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 4
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 20.244 s; max RSS: 107429888 KB
- Notes: max RSS 107429888 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Extend the toy greybody-inspired partial-mixing control to K=10,11 (N=1024,2048) with matrix-free state updates and compare the p_mix dependence at larger N, without claiming a physical greybody factor.
- Compute subsystem-resolved entropies for a four-party split of the toy radiation plus black hole and test the corresponding Shannon-type entropy inequalities with fixed seeds.
- Add a seeded statistical diagnostic of per-seed mixing counts and central-entropy variance versus p_mix at N=64..512, with dense cross-checks for K<=7.

## Resource usage

- Daily cycles: 6/12 (remaining today: 6)
- Runtime today: 33.964 s
- LLM calls/tokens today: 6/2494

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-016
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
