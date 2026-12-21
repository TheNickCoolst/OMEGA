# Research Cycle 0021 - T-017: Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model

- Date (UTC): 2026-12-21T00:00:24+00:00
- Task: T-017 (priority 17)
- Status: **completed**
- Runtime: 115.088 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=486, fallbacks=0
- Report files: theory theories/T-017-larger-n-greybody-inspired-emission-and-four-par.md; dashboard data rebuilt separately
- Next task: T-018 - Four-party entropy residuals under toy greybody partial mixing and five-party Shannon checks at N=1024,2048 (implementation); prompt: `prompts/generated/T-018-four-party-entropy-residuals-under-toy-greybody.md`

## Objective

Extend the T-016 toy greybody-inspired partial-mixing control to larger dimensions N=1024,2048 (K=10,11) with matrix-free methods, compare the p_mix dependence across N, and test four-party entropy inequalities for a split of the toy radiation plus remaining black hole, keeping every claim strictly within the toy model and zero-cost limits.

## Equations

- N = d^K with d=2 and K=10,11 (N=1024,2048); matrix-free state psi_k of shape (dim B_k, dim R_k)
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Central seed-averaged entropy S_c(p_mix) and observed Schmidt-bound deficit versus p_mix at K=10,11, compared with K=6,8
- Four-party toy entropy combinations for a split of radiation and remaining black hole: strong subadditivity I(A:BC) <= I(A:B)+I(A:C), weak monotonicity, and Shannon-type inequality residuals with fixed seeds

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-11: Greybody-inspired p_mix entropy decrease persists at N=1024,2048 with fast-firs… | **NUMERICALLY_SUPPORTED** | Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=64..2048 (d=2, K=… | `e480b2ea2e237837` |
| C-PAGE-12: Four-party Shannon-type entropy inequalities hold with nonzero seed-averaged re… | **NUMERICALLY_SUPPORTED** | Numerical toy-model statement for the pure finite-dimensional random-unitary model at N=128..2048 (d=2, K=7..… | `5ce5f51e7bd9ce60` |

### C-PAGE-11 - Greybody-inspired p_mix entropy decrease persists at N=1024,2048 with fast-first-step matrix-free trajectories

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional toy model (d=2) with 64 fixed seeds at K=[6, 8, 10, 11] (N=64,256,1024,2048) and p_mix in [1.0, 0.75, 0.5, 0.25, 0.0], each step applies the full Haar-random unitary on B_{k-1} with probability p_mix and the fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise. For K=10,11 the first step draws a Haar-random unit vector in N dimensions (the exact distribution of U_1|0...0> for Haar U_1); later steps use explicit Haar or diagonal controlled kernels. The seed-averaged central radiation entropy decreases strictly as p_mix decreases at every K: K=6 (N=64): 1.5786 -> 1.4432 -> 1.1609 -> 0.7283 -> 0.0000; K=8 (N=256): 2.2695 -> 2.1225 -> 1.9024 -> 1.2290 -> 0.0000; K=10 (N=1024): 2.9673 -> 2.8222 -> 2.4875 -> 1.7765 -> 0.0000; K=11 (N=2048): 3.2156 -> 3.0268 -> 2.7250 -> 2.0209 -> 0.0000 (p_mix order 1.00, 0.75, 0.50, 0.25, 0.00), with every adjacent drop positive and at least 2.5 combined standard errors. At p_mix=1 the central entropies are K=6 (N=64): 1.5786+-0.0077; K=8 (N=256): 2.2695+-0.0033; K=10 (N=1024): 2.9673+-0.0021; K=11 (N=2048): 3.2156+-0.0011; at p_mix=0.5 they are K=6 (N=64): 1.1609+-0.0685; K=8 (N=256): 1.9024+-0.0627; K=10 (N=1024): 2.4875+-0.0845; K=11 (N=2048): 2.7250+-0.0903; at p_mix=0 the entropy curve is zero to numerical precision. At p_mix=1 every one of the 64 seeds turns over at a central step at each K, and the exact finite-size Haar Page-average deficit is matched within predeclared |residual| <= 0.05 and |z| <= 3.0: K=6: residual=+0.0099, z=+1.30; K=8: residual=+0.0054, z=+1.65; K=10: residual=-0.0010, z=-0.46; K=11: residual=+0.0004, z=+0.36. Every trajectory stays exactly unitary and pure: maximum unitarity error <= 1e-12, maximum state-norm error <= 1e-12, maximum rho_B-rho_R entropy complement error <= 1e-10, maximum reduced trace/purity identity error <= 1e-10, maximum final entropy <= 1e-10, final purity equal to 1 to <= 1e-10, and maximum Schmidt-bound violation <= 1e-10. The fast-first-step trajectories agree with explicit dense Kronecker step operators and dense reduced-state entropies at K=4..7 (N=16..128), p_mix in [1.0, 0.5, 0.25] and 16 fixed seeds (K=4 (N=16): max |dS| <= 1e-10; K=5 (N=32): max |dS| <= 1e-10; K=6 (N=64): max |dS| <= 1e-10; K=7 (N=128): max |dS| <= 1e-10; maximum difference <= 1e-10); a deterministic rerun reproduces all curves, central means, standard errors and mixing counts to <= 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement at finite N up to 2048; p_mix is a declared toy mixing probability, not a physical greybody factor.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2, K=6,8,10,11 (N=64..2048) and p_mix grid (1.0,0.75,0.5,0.25,0.0); initial state |0...0> on B_0 with radiation empty; At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; Fixed seeds are 20261220..20261283 (64 seeds); mean and standard error use sample standard deviation with ddof=1; For K=10,11 the k=1 step samples a Haar-random unit vector in N dimensions instead of forming and multiplying the N x N matrix U_1; this has the same toy distribution as U_1|0...0> for Haar U_1. Later steps use explicit Haar unitaries or diagonal phases on B_{k-1} of dimension at most 2^{K-2}; Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic random starts and tolerance 1e-12; Dense cross-check uses explicit Kronecker step operators and dense reduced-state diagonalization with the same seeded RNG stream and fast-first-step branch for K=4..7 (N=16..128), p_mix in {1.0,0.5,0.25} and 16 seeds; Predeclared thresholds: adjacent central-entropy drop >= 2.5 combined standard errors, relative SEM <= 15% for p_mix > 0, p=1 Page-deficit |residual| <= 0.05 and |z| <= 3.0, error tolerances <= 1e-10 (unitarity <= 1e-12), dense/Lanczos difference <= 1e-10

**Scope:** Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=64..2048 (d=2, K=6,8,10,11), 64 fixed seeds and the declared p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking rate or semiclassical calculation. No continuum, quantum-gravity or information-paradox claim is made. H-028 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_large_greybody_dense_crosscheck | numeric | yes | Fast-first-step greybody trajectories are cross-checked against explicit dense Kronecker step operators and dense reduced-state entropies for K=[4, 5, 6, 7] (N=16,32,64,128), p_mix=[1.0, 0.5, 0.25] and 16 fixed seeds on… |
| numeric_large_greybody_monotone_deficit | numeric | yes | Greybody-inspired partial mixing decreases the seed-averaged central toy radiation entropy monotonically as p_mix decreases over [1.0, 0.75, 0.5, 0.25, 0.0] at each fixed K in [6, 8, 10, 11] (N=64,256,1024,2048) with 64… |
| numeric_large_greybody_purity_unitarity | numeric | yes | Over K=[6, 8, 10, 11] (N=64..2048), p_mix=[1.0, 0.75, 0.5, 0.25, 0.0] and 64 fixed seeds, every trajectory uses exactly unitary controlled kernels and remains pure: maximum unitarity error <= 1e-12, maximum state-norm e… |
| numeric_large_greybody_standard_errors | numeric | yes | Seed-averaged central entropies and standard errors over 64 fixed seeds at K=[6, 8, 10, 11]: all curve standard errors are finite and non-negative; for p_mix > 0 the central relative standard error is <= 15%; at p_mix=0… |
| numeric_large_greybody_deterministic_rerun | numeric | yes | Independent deterministic rerun of the K=[6, 8, 10, 11] greybody ensemble over 64 fixed seeds reproduces every mean curve, central entropy, standard error and mean mixing count: maximum absolute difference <= 1e-12 for … |
| critic_large_greybody_scope | critic | yes | p_mix is a declared toy mixing probability in a finite-dimensional unitary toy model. With probability p_mix a Haar-random unitary acts on B_{k-1}; otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k} acts wit… |
| critic_large_greybody_fast_step | critic | yes | For K=10,11 the first step samples a Haar-random unit vector in N dimensions instead of forming an N x N Haar matrix. This has the exact same distribution as U_1\|0...0> for Haar U_1, so all entropy statistics have the … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `e480b2ea2e237837471baa77afde149e87b9e43de813fc9ac06ff06529621c0a`

### C-PAGE-12 - Four-party Shannon-type entropy inequalities hold with nonzero seed-averaged residuals in the pure toy state at N=128..2048

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the pure-state random-unitary toy model at K=[7, 8, 9, 10, 11] (N=128..2048, d=2), even steps k=6..K-2 and 64 fixed seeds, split the radiation into nonempty contiguous blocks A|B|C with sizes a=floor(k/3), b=floor((k-a)/2), c=k-a-b, and let D=B_k (dim 2^(K-k)) be the remaining black hole. For every seed and step, all 12 strong-subadditivity / weak-monotonicity residuals S_XY+S_YZ-S_Y-S_XYZ (triple entropies from the exact pure-state complement) are non-negative: overall minimum residual 0.7964 and maximum violation <= 1e-10. Pair subadditivity and Araki-Lieb violations are <= 1e-10; pair complement identities S_AB=S_CD, S_AC=S_BD, S_AD=S_BC hold to <= 1e-10; reduced trace, hermiticity and state-norm errors are <= 1e-10; pairwise Lanczos entropies agree with dense diagonalization of the same reduced matrices to <= 1e-10; and I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) holds to <= 1e-10. The seed-averaged residuals are nonzero: K=7 k=6 (blocks 2:2:2, dim D=2): min SSA mean=1.0062, min pair MI mean=0.1726, I3=-0.8336+-0.0057, I(A:BC)-I(A:B)-I(A:C)=0.8336; K=8 k=6 (blocks 2:2:2, dim D=4): min SSA mean=1.8282, min pair MI mean=0.4360, I3=-1.3922+-0.0056, I(A:BC)-I(A:B)-I(A:C)=1.3922; K=9 k=6 (blocks 2:2:2, dim D=8): min SSA mean=1.6542, min pair MI mean=0.2200, I3=-1.4342+-0.0042, I(A:BC)-I(A:B)-I(A:C)=1.4342; K=9 k=8 (blocks 2:3:3, dim D=2): min SSA mean=1.0133, min pair MI mean=0.0442, I3=-0.9690+-0.0032, I(A:BC)-I(A:B)-I(A:C)=0.9690; K=10 k=6 (blocks 2:2:2, dim D=16): min SSA mean=1.2700, min pair MI mean=0.1081, I3=-1.1619+-0.0020, I(A:BC)-I(A:B)-I(A:C)=1.1619; K=10 k=8 (blocks 2:3:3, dim D=4): min SSA mean=1.8351, min pair MI mean=0.1104, I3=-1.7247+-0.0027, I(A:BC)-I(A:B)-I(A:C)=1.7247; K=11 k=6 (blocks 2:2:2, dim D=32): min SSA mean=0.8218, min pair MI mean=0.0550, I3=-0.7668+-0.0014, I(A:BC)-I(A:B)-I(A:C)=0.7668; K=11 k=8 (blocks 2:3:3, dim D=8): min SSA mean=2.3034, min pair MI mean=0.2298, I3=-2.0737+-0.0020, I(A:BC)-I(A:B)-I(A:C)=2.0737; K=11 k=10 (blocks 3:3:4, dim D=2): min SSA mean=1.1508, min pair MI mean=0.0457, I3=-1.1052+-0.0012, I(A:BC)-I(A:B)-I(A:C)=1.1052. At every row all 12 SSA residual means are >= 0.05 with relative standard error <= 15%; all 6 pair mutual informations have mean >= 0.01, positive per-seed minimum and relative standard error <= 15%; and I3(A:B:C) with D spectator is negative for every seed with |mean| >= 0.1 and relative standard error <= 15%. The residual I(A:BC)-I(A:B)-I(A:C) equals -I3 and is measured positive here; the general inequality I(A:BC) <= I(A:B)+I(A:C) is not a valid Shannon inequality and is not claimed. Direct dense cross-checks of all 4 singles, 6 pairs and 4 triples at K=[5, 6, 7] (N=32,64,128), steps=[4] and 8 seeds agree with the Lanczos pipeline to <= 1e-10 (K=5 (N=32): max |dS| <= 1e-10; K=6 (N=64): max |dS| <= 1e-10; K=7 (N=128): max |dS| <= 1e-10); a deterministic rerun reproduces every mean and standard error to <= 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement; all quantities are toy entropy combinations.

**Assumptions:** Finite-dimensional random-unitary toy model with N=d^K, d=2 and K=7,8,9,10,11 (N=128..2048); initial state |0...0> on B_0 with radiation empty; At step k the pure state on R_k (x) B_k is split into four parties A|B|C|D: A, B, C are contiguous nonempty radiation qubit blocks of sizes a=floor(k/3), b=floor((k-a)/2), c=k-a-b, and D=B_k is the remaining black hole of dimension 2^{K-k}; Even steps k=6,8,...,K-2 are analyzed for 64 fixed seeds 20261220..20261283; steps satisfy 6 <= k < K so all three radiation blocks and D are nonempty; States are propagated matrix-free with a Haar-random unit vector at k=1 (same toy distribution as U_1|0...0>) and explicit Haar unitaries on B_{k-1} for k>=2; entropies use reduced density matrices on singles and pairs with exact pure-state complement substitution for triples; Pairwise Lanczos entropies are cross-checked against dense diagonalization on the same reduced matrices at every row; the dense four-party cross-check explicitly builds all 14 nonempty proper subsets at K=5,6,7, step k=4 and 8 fixed seeds using the full-Haar trajectory; Inequalities checked: pair subadditivity I(X:Y)>=0, Araki-Lieb bounds I(X:Y)<=2 min(S_X,S_Y), strong subadditivity S_XY+S_YZ-S_Y-S_XYZ>=0 for all distinct X,Y,Z with W the remaining party, and weak-monotonicity forms included in these 12 residuals; Definitions: I(X:Y)=S_X+S_Y-S_XY, I(A:BC)=S_A+S_BC-S_ABC with S_ABC=S_D, I3(A:B:C)=I(A:B)+I(A:C)-I(A:BC), and measured residual I(A:BC)-I(A:B)-I(A:C)=-I3; Predeclared thresholds: identity/violation errors <= 1e-10, Lanczos/dense difference <= 1e-10, SSA residual mean >= 0.05, pair MI mean >= 0.01, |I3 mean| >= 0.1, relative SEM <= 15%

**Scope:** Numerical toy-model statement for the pure finite-dimensional random-unitary model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared four-party split only. All entropies are toy entropy combinations; vanishing identities and inequality signs follow from finite-dimensional quantum entropy algebra and global purity. The naive form I(A:BC) <= I(A:B)+I(A:C) is not a general Shannon inequality and is not claimed; its residual equals -I3 and is measured here. No physical Hawking, greybody, quantum-gravity or information-paradox claim is made. H-029 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_four_party_identities | numeric | yes | Four-party split A\|B\|C\|D with A, B, C contiguous radiation blocks and D the remaining black hole, for K=[7, 8, 9, 10, 11] (N=128..2048), even steps k=6..K-2 and 64 fixed seeds. For the pure global state all 12 strong… |
| numeric_four_party_dense_crosscheck | numeric | yes | Direct dense cross-check of four-party reduced matrices at K=[5, 6, 7] (N=32,64,128), steps=[4] and 8 fixed seeds, evaluating all 4 singles, 6 pairs and 4 triples explicitly: K=5 (N=32): max \|dS\| <= 1e-10, complement … |
| numeric_four_party_signal | numeric | yes | Nonzero seed-averaged four-party signal over 64 fixed seeds at K=[7, 8, 9, 10, 11]: K=7 k=6 (A:B:C\|D dim D=2): min SSA mean=1.0062, min pair MI mean=0.1726, I3=-0.8336+-0.0057, I(A:BC)-I(A:B)-I(A:C)=0.8336; K=8 k=6 (A:… |
| numeric_four_party_standard_errors | numeric | yes | Standard errors over 64 fixed seeds for K=[7, 8, 9, 10, 11] are computed from sample standard deviation with ddof=1 for all subset entropies, all 12 SSA residuals, all 6 pair mutual informations, the tripartite informat… |
| numeric_four_party_deterministic_rerun | numeric | yes | Independent deterministic rerun of the K=[7, 8, 9, 10, 11] four-party ensemble over 64 fixed seeds reproduces all subset entropies, SSA residuals, pair mutual informations, tripartite information and standard errors: ma… |
| critic_four_party_scope | critic | yes | Four-party diagnostics split the pure toy state into four parties A\|B\|C\|D: A, B and C are nonempty contiguous blocks of the emitted radiation qubits and D is the remaining black hole at step k. All entropies are toy-… |
| critic_four_party_inequality_forms | critic | yes | The valid Shannon-type inequalities checked are pair subadditivity I(X:Y) >= 0, Araki-Lieb bounds, strong subadditivity S_XY+S_YZ-S_Y-S_XYZ >= 0 (including weak monotonicity forms) for the four-party pure state with exa… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `5ce5f51e7bd9ce60b2de0c952df4b1376ab35c29f8b2f4d995433b3b545b58dd`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-11 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-12 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 486
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- N = d^K with d=2 and K=10,11 (N=1024,2048); matrix-free state psi_k of shape (dim B_k, dim R_k)
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Central seed-averaged entropy S_c(p_mix) and observed Schmidt-bound deficit versus p_mix at K=10,11, compared with K=6,8
- Four-party toy entropy combinations for a split of radiation and remaining black hole: strong subadditivity I(A:BC) <= I(A:B)+I(A:C), weak monotonicity, and Shannon-type inequality residuals with fixed seeds
- The T-016 toy p_mix dependence persists at N=1024,2048 and four-party entropy inequalities hold in the pure finite-dimensional toy state with a nonzero seed-averaged signal.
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

- Runtime: 115.038 s; max RSS: 288374784 KB
- Notes: max RSS 288374784 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Extend four-party entropy diagnostics to the T-016 greybody-inspired partial-mixing ensemble at K=7..11 and compare inequality residuals across p_mix values.
- Add five-party Shannon-type entropy inequality checks for a split of toy radiation plus remaining black hole at K=7..11 with fixed seeds and dense cross-checks at small N.
- Measure conditional entropy and mutual information curves as functions of step k at N=1024,2048 and compare with the exact Page-average reference, within the toy model only.

## Resource usage

- Daily cycles: 1/12 (remaining today: 11)
- Runtime today: 115.088 s
- LLM calls/tokens today: 1/486

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-017
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
