# Research Cycle 0022 - T-018: Four-party entropy residuals under toy greybody partial mixing and five-party Shannon checks at N=1024,2048

- Date (UTC): 2026-12-21T06:05:14+00:00
- Task: T-018 (priority 18)
- Status: **completed**
- Runtime: 117.267 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=510, fallbacks=0
- Report files: theory theories/T-018-four-and-five-party-toy-entropy-residuals-under.md; dashboard data rebuilt separately
- Next task: T-019 - Conditional entropy and mutual information curves versus step k under toy greybody partial mixing at N=1024,2048 (implementation); prompt: `prompts/generated/T-019-conditional-entropy-and-mutual-information-curve.md`

## Objective

Extend the T-017 toy four-party entropy program to the T-016 greybody-inspired partial-mixing ensemble across p_mix at K=7..11 (N=128..2048), measure how four-party inequality residuals and pair mutual informations depend on the declared toy mixing probability, and test five-party Shannon-type entropy inequalities for a split of the toy radiation plus remaining black hole with fixed seeds and dense cross-checks at small N.

## Equations

- Four-party toy split A|B|C|D at even steps k=6..K-2 with A, B, C contiguous radiation blocks and D=B_k the remaining black hole
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- SSA / weak-monotonicity residuals S_XY+S_YZ-S_Y-S_XYZ for four parties and tested Shannon-type inequalities for a five-party split
- Seed-averaged residuals and pair mutual informations as functions of p_mix at fixed N, with exact purity-based identities and dense cross-checks at small N

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-13: Four-party toy entropy residuals decrease strictly with p_mix while SSA, purity… | **NUMERICALLY_SUPPORTED** | Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=128..2048 (d=2, K… | `a0304159f3606868` |
| C-PAGE-14: Five-party Shannon-type toy entropy inequalities hold with positive seed-averag… | **NUMERICALLY_SUPPORTED** | Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=128..2048 (d=2, K… | `d42411b350f5a0fa` |

### C-PAGE-13 - Four-party toy entropy residuals decrease strictly with p_mix while SSA, purity and complement identities hold at N=128..2048

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional unitary toy model (d=2) with 64 fixed seeds at K=7, 8, 9, 10, 11 (N=128..2048), even steps k=6..K-2 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00], split the emitted radiation into nonempty contiguous blocks A|B|C with sizes a=floor(k/3), b=floor((k-a)/2), c=k-a-b and let D=B_k (dim 2^(K-k)) be the remaining black hole. Each step applies a Haar-random unitary on B_{k-1} with probability p_mix and the fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise; for K=7..11 the k=1 step draws a Haar-random unit vector when mixed (same toy distribution as U_1|0...0>). For every seed, step and p_mix all 12 strong-subadditivity / weak-monotonicity residuals, pair subadditivity, Araki-Lieb bounds, pair complement identities S_AB=S_CD, S_AC=S_BD, S_AD=S_BC, reduced trace/hermiticity/state-norm errors, pairwise Lanczos-versus-dense entropies and the identity I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) stay within the predeclared 1e-10 tolerances, and trajectories stay unitary and pure within 1e-12 and 1e-12. The seed-averaged minimum SSA residual mean, minimum pair mutual information mean and |I3(A:B:C)| decrease strictly as p_mix decreases at every (K,k): K=7 k=6: min SSA 0.9819->0.8639->0.6839->0.4089->0.0000, min pair MI 0.1483->0.1188->0.0935->0.0553->0.0000, |I3| 0.8336->0.7452->0.5903->0.3535->0.0000, min adjacent z=2.51; K=8 k=6: min SSA 1.8004->1.5457->1.2061->0.6947->0.0000, min pair MI 0.4082->0.3291->0.2471->0.1404->0.0000, |I3| 1.3922->1.2166->0.9590->0.5543->0.0000, min adjacent z=3.07; K=9 k=6: min SSA 1.6397->1.3995->1.0390->0.5244->0.0000, min pair MI 0.2055->0.1680->0.1201->0.0594->0.0000, |I3| 1.4342->1.2316->0.9189->0.4650->0.0000, min adjacent z=3.48; K=9 k=8: min SSA 1.0133->0.8835->0.6562->0.3309->0.0000, min pair MI 0.0442->0.0356->0.0250->0.0134->0.0000, |I3| 0.9690->0.8479->0.6312->0.3176->0.0000, min adjacent z=3.33; K=10 k=6: min SSA 1.2622->1.0635->0.7898->0.4784->0.0000, min pair MI 0.1003->0.0813->0.0607->0.0348->0.0000, |I3| 1.1619->0.9822->0.7291->0.4436->0.0000, min adjacent z=3.02; K=10 k=8: min SSA 1.8351->1.5703->1.1712->0.7123->0.0000, min pair MI 0.1104->0.0903->0.0649->0.0383->0.0000, |I3| 1.7247->1.4800->1.1063->0.6740->0.0000, min adjacent z=3.30; K=11 k=6: min SSA 0.8179->0.6669->0.4957->0.2701->0.0000, min pair MI 0.0510->0.0404->0.0304->0.0166->0.0000, |I3| 0.7668->0.6265->0.4653->0.2536->0.0000, min adjacent z=2.93; K=11 k=8: min SSA 2.2964->1.9105->1.4477->0.7959->0.0000, min pair MI 0.2227->0.1785->0.1318->0.0710->0.0000, |I3| 2.0737->1.7320->1.3159->0.7248->0.0000, min adjacent z=3.09; K=11 k=10: min SSA 1.1495->1.0221->0.8627->0.5682->0.0000, min pair MI 0.0443->0.0363->0.0278->0.0169->0.0000, |I3| 1.1052->0.9858->0.8348->0.5513->0.0000, min adjacent z=2.54. Every adjacent drop is positive with combined z >= 2.0 (smallest observed z=2.51); at p_mix=0 all four-party residuals, pair mutual informations and I3 are zero to the predeclared 1e-12 tolerance. At every p_mix>0 row the seed-averaged signal satisfies min SSA mean >= 0.05 and min pair MI mean >= 0.01 and |I3| >= 0.1 with relative standard error <= 20%; at p_mix=1 the values are: K=7 k=6: min SSA mean=0.9819+-0.0048, min pair MI mean=0.1483+-0.0025, I3 mean=-0.8336+-0.0057; K=8 k=6: min SSA mean=1.8004+-0.0044, min pair MI mean=0.4082+-0.0023, I3 mean=-1.3922+-0.0056; K=9 k=6: min SSA mean=1.6397+-0.0031, min pair MI mean=0.2055+-0.0019, I3 mean=-1.4342+-0.0042; K=9 k=8: min SSA mean=1.0133+-0.0031, min pair MI mean=0.0442+-0.0012, I3 mean=-0.9690+-0.0032; K=10 k=6: min SSA mean=1.2622+-0.0016, min pair MI mean=0.1003+-0.0009, I3 mean=-1.1619+-0.0020; K=10 k=8: min SSA mean=1.8351+-0.0027, min pair MI mean=0.1104+-0.0010, I3 mean=-1.7247+-0.0027; K=11 k=6: min SSA mean=0.8179+-0.0013, min pair MI mean=0.0510+-0.0004, I3 mean=-0.7668+-0.0014; K=11 k=8: min SSA mean=2.2964+-0.0015, min pair MI mean=0.2227+-0.0008, I3 mean=-2.0737+-0.0020; K=11 k=10: min SSA mean=1.1495+-0.0011, min pair MI mean=0.0443+-0.0005, I3 mean=-1.1052+-0.0012; every seed at p_mix=1 has I3<0 and positive minimum SSA residual. Direct dense cross-checks of all 14 nonempty proper subsets at K=5, 6, 7 (N=32,64,128), step k=4, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds agree with the Lanczos pipeline and complement identities within the predeclared 1e-10 tolerance; an independent deterministic rerun on the declared 8-seed subset, K=7, 9, 11 and the full p_mix grid reproduces every subset mean, standard error and global error metric within 1e-12. This is a NUMERICALLY_SUPPORTED finite-N toy-model statement; all quantities are toy entropy combinations and p_mix is not a physical greybody factor.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2, K=7,8,9,10,11 (N=128..2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0); At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary; Fixed seeds are 20261220..20261283 (64 seeds); sample means and standard errors (ddof=1) are reported over seeds; For K=7..11 the k=1 step samples a Haar-random unit vector in N dimensions when mixed (same toy distribution as U_1|0...0>) and a diagonal product state when suppressed; later steps use explicit Haar or diagonal controlled kernels on B_{k-1} of dimension at most 2^{K-2}; Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; four-party blocks are a=floor(k/3), b=floor((k-a)/2), c=k-a-b for even steps k=6..K-2, with D=B_k; Dense cross-check builds all 14 nonempty proper subsets of A|B|C|D explicitly with dense reduced-matrix diagonalization for K=5, 6, 7 (N=32,64,128), k=4, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds using the same seeded greybody RNG stream; Predeclared thresholds: adjacent p_mix drop >= 2.0 combined standard errors, relative standard error <= 20% at p_mix>0, min SSA mean >= 0.05, min pair MI mean >= 0.01, |I3| >= 0.1, identity/violation and dense/Lanczos errors <= 1e-10, p_mix=0 residuals <= 1e-12, deterministic-subset rerun difference <= 1e-12; rerun subset is seeds[:8], K=7,9,11 and the full p_mix grid

**Scope:** Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. No quantum-gravity or information-paradox claim is made. H-030 covers both C-PAGE-13 and C-PAGE-14 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_t018_four_party_identities | numeric | yes | Four-party greybody partial-mixing split A\|B\|C\|D (A, B, C contiguous nonempty radiation blocks and D=B_k the remaining black hole) over K=7, 8, 9, 10, 11 (N=128..2048), even steps k=6..K-2, p_mix in [1.00, 0.75, 0.50… |
| numeric_t018_four_party_p_mix_dependence | numeric | yes | At every (K,k) row over K=7, 8, 9, 10, 11, even steps k=6..K-2 and 64 fixed seeds, the seed-averaged minimum SSA residual mean, minimum pair mutual information mean and \|I3(A:B:C)\| strictly decrease as p_mix decreases… |
| numeric_t018_four_party_signal | numeric | yes | Nonzero seed-averaged four-party signal over 64 fixed seeds for every p_mix>0 row at K=7, 8, 9, 10, 11 and even steps k=6..K-2: all 12 SSA residual means are >= 0.05 with relative standard error <= 20%; all 6 pair mutua… |
| numeric_t018_four_party_dense_crosscheck | numeric | yes | Direct dense cross-check of four-party reduced matrices for greybody partial-mixing trajectories at K=5, 6, 7 (N=32,64,128), step k=4, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds (15 rows). All 14 nonempty… |
| numeric_t018_standard_errors | numeric | yes | Standard errors over 64 fixed seeds are computed with ddof=1 for every four-party and five-party residual, mutual information and subset statistic across all 45 four-party and 45 five-party rows. Every reported standard… |
| numeric_t018_deterministic_rerun | numeric | yes | Independent deterministic rerun of the declared subset of four-party and five-party greybody analyses over 8 fixed seeds (20261220..20261227), K=7, 9, 11 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] reproduces every subs… |
| critic_t018_toy_model_scope | critic | yes | p_mix in [0,1] is a declared toy mixing probability in a finite-dimensional unitary toy model. With probability p_mix a Haar-random unitary acts on B_{k-1}; otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k}… |
| critic_t018_fast_first_and_purity | critic | yes | The first step k=1 draws a Haar-random unit vector in N dimensions when mixed and a diagonal-phase product state when suppressed, matching the exact RNG stream of the T-016 fast-first-step greybody simulator; steps k>=2… |
| critic_t018_four_party_inequality_forms | critic | yes | The four-party checks use valid finite-dimensional quantum entropy inequalities: pair subadditivity I(X:Y)>=0, Araki-Lieb bounds I(X:Y)<=2 min(S_X,S_Y), strong subadditivity S_XY+S_YZ-S_Y-S_XYZ>=0 (including weak-monoto… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `a0304159f360686867d25bf7fbdb373e5bd897d2d439fa2cb90a72191ac2382f`

### C-PAGE-14 - Five-party Shannon-type toy entropy inequalities hold with positive seed-averaged residuals at N=128..2048

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the pure finite-dimensional toy model (d=2) with 64 fixed seeds at K=7, 8, 9, 10, 11 (N=128..2048), even steps k=6..K-2 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00], split the emitted radiation into nonempty contiguous blocks A|B|C|E with sizes a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), e=k-a-b-c and let D=B_k (dim 2^(K-k)) be the remaining black hole. Trajectories use the same greybody-inspired unitary controlled kernels as the four-party run. The marginal subset table contains all 15 singles and pairs of A|B|C|E|D with exact pure-state complements for triple and quadruple unions. For every seed, step and p_mix all 90 disjoint-pair subadditivity residuals, all 195 disjoint strong-subadditivity / weak-monotonicity / conditional-mutual-information residuals S_XY+S_YZ-S_Y-S_XYZ, all 90 Araki-Lieb bounds and all 195 chain-rule identities I(X:YZ)=I(X:Y)+I(X:Z|Y) stay within the predeclared 1e-10 tolerance; reduced matrix errors and pairwise Lanczos-versus-dense entropy differences stay within 1e-10, and trajectories stay unitary and pure within 1e-12 and 1e-12. For every p_mix>0 row the seed-averaged minimum SSA/CMI residual and minimum pair mutual information are positive with relative standard error <= 30%, and all 10 pair mutual informations are positive with relative standard error <= 30%; across p_mix>0 rows the minimum-mean values range from 0.0005 to 0.0948 and the largest relative standard error is 26.5%. At p_mix=1 the values are: K=7 k=6: min SSA mean=0.0224+-0.0012, min pair MI mean=0.0224+-0.0012; K=8 k=6: min SSA mean=0.0185+-0.0009, min pair MI mean=0.0185+-0.0009; K=9 k=6: min SSA mean=0.0094+-0.0006, min pair MI mean=0.0094+-0.0006; K=9 k=8: min SSA mean=0.0344+-0.0008, min pair MI mean=0.0344+-0.0008; K=10 k=6: min SSA mean=0.0039+-0.0003, min pair MI mean=0.0039+-0.0003; K=10 k=8: min SSA mean=0.0948+-0.0007, min pair MI mean=0.0948+-0.0007; K=11 k=6: min SSA mean=0.0021+-0.0001, min pair MI mean=0.0021+-0.0001; K=11 k=8: min SSA mean=0.0487+-0.0004, min pair MI mean=0.0487+-0.0004; K=11 k=10: min SSA mean=0.0098+-0.0002, min pair MI mean=0.0098+-0.0002. At p_mix=0 all entropies, inequalities and mutual informations are zero to the predeclared 1e-12 tolerance. Direct dense cross-checks of all 30 nonempty proper subsets and 15 complement pairs at K=5, 6, 7 (N=32,64,128), steps k=4 for K=5,6 and k=4,6 for K=7, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds agree with the Lanczos pipeline and complement identities within the predeclared 1e-10 tolerance; an independent deterministic rerun on the declared 8-seed subset, K=7, 9, 11 and the full p_mix grid reproduces every subset mean, standard error and global error metric within 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement; no physical claim is made.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2, K=7,8,9,10,11 (N=128..2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0); At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary; Fixed seeds are 20261220..20261283 (64 seeds); sample means and standard errors (ddof=1) are reported over seeds; For K=7..11 the k=1 step samples a Haar-random unit vector in N dimensions when mixed and a diagonal product state when suppressed; later steps use explicit Haar or diagonal controlled kernels on B_{k-1} of dimension at most 2^{K-2}; Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; five-party blocks are a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), e=k-a-b-c for even steps k=6..K-2, with D=B_k; Five-party subset table: 15 explicit single and pair entropies S_X for |X|=1,2 on A|B|C|E|D with exact pure-state complements S_X=S_{ABCDE\X} for triple and quadruple unions; tested set consists of 90 disjoint-pair subadditivity residuals, 195 disjoint triple-mask SSA/weak-monotonicity/CMI residuals S_XY+S_YZ-S_Y-S_XYZ, 90 Araki-Lieb bounds and 195 chain-rule identities I(X:YZ)=I(X:Y)+I(X:Z|Y) over ordered pairs of distinct parties X,Y,Z; Dense cross-check builds all 30 nonempty proper subsets of A|B|C|E|D explicitly with dense reduced-matrix diagonalization for K=5, 6, 7 (N=32,64,128), steps k=4 (K=5,6,7) and k=6 (K=7), p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds using the same seeded greybody RNG stream; Predeclared thresholds: identity/violation and dense/Lanczos errors <= 1e-10, relative standard error <= 30% at p_mix>0 for min SSA, min pair MI and all 10 pair mutual informations, means positive at p_mix>0, entropies/residuals <= 1e-12 at p_mix=0, deterministic-subset rerun difference <= 1e-12; rerun subset is seeds[:8], K=7,9,11 and the full p_mix grid

**Scope:** Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. Only the declared five-party subset table and its tested Shannon-type forms are checked; no completeness claim beyond this subset table is made. H-030 covers both C-PAGE-13 and C-PAGE-14 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_t018_five_party_identities | numeric | yes | Five-party greybody partial-mixing split A\|B\|C\|E\|D with four contiguous nonempty radiation blocks of sizes a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), e=k-a-b-c and D=B_k the remaining black hole, over K=7, … |
| numeric_t018_five_party_signal | numeric | yes | Nonzero seed-averaged five-party signal over 64 fixed seeds for every p_mix>0 row at K=7, 8, 9, 10, 11 and even steps k=6..K-2: the seed-averaged minimum SSA/CMI residual and minimum pair mutual information are positive… |
| numeric_t018_five_party_dense_crosscheck | numeric | yes | Direct dense cross-check of five-party reduced matrices for greybody partial-mixing trajectories at K=5, 6, 7 (N=32,64,128), steps k=4 for K=5,6 and k=4,6 for K=7, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed see… |
| numeric_t018_standard_errors | numeric | yes | Standard errors over 64 fixed seeds are computed with ddof=1 for every four-party and five-party residual, mutual information and subset statistic across all 45 four-party and 45 five-party rows. Every reported standard… |
| numeric_t018_deterministic_rerun | numeric | yes | Independent deterministic rerun of the declared subset of four-party and five-party greybody analyses over 8 fixed seeds (20261220..20261227), K=7, 9, 11 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] reproduces every subs… |
| critic_t018_toy_model_scope | critic | yes | p_mix in [0,1] is a declared toy mixing probability in a finite-dimensional unitary toy model. With probability p_mix a Haar-random unitary acts on B_{k-1}; otherwise the fixed-partition diagonal unitary D_k (x) I_{E_k}… |
| critic_t018_fast_first_and_purity | critic | yes | The first step k=1 draws a Haar-random unit vector in N dimensions when mixed and a diagonal-phase product state when suppressed, matching the exact RNG stream of the T-016 fast-first-step greybody simulator; steps k>=2… |
| critic_t018_five_party_inequality_forms | critic | yes | The five-party checks use a declared subset table on A\|B\|C\|E\|D: 15 explicit single and pair entropies with exact pure-state complements for triple and quadruple unions, and 90 disjoint-pair subadditivity residuals, … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `d42411b350f5a0fae08659c9ddc6f74afa8a23c84af3177e497df0c1cf20862c`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-13 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-14 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 510
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Four-party toy split A|B|C|D at even steps k=6..K-2 with A, B, C contiguous radiation blocks and D=B_k the remaining black hole
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- SSA / weak-monotonicity residuals S_XY+S_YZ-S_Y-S_XYZ for four parties and tested Shannon-type inequalities for a five-party split
- Seed-averaged residuals and pair mutual informations as functions of p_mix at fixed N, with exact purity-based identities and dense cross-checks at small N
- Toy greybody partial mixing changes four-party residuals while preserving SSA and purity, and five-party Shannon-type inequalities hold in the pure finite-dimensional toy state with a nonzero seed-averaged signal.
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

- Runtime: 117.218 s; max RSS: 289226752 KB
- Notes: max RSS 289226752 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Measure conditional entropy and mutual information curves as functions of step k at N=1024,2048 under toy greybody partial mixing, within the toy model only.
- Extend five-party Shannon-type diagnostics to a six-party split with matrix-free Lanczos entropies and dense cross-checks at small N.
- Test alternative fixed-partition kernel phases or non-unitary controls for four-party and five-party residual scaling at larger N.

## Resource usage

- Daily cycles: 3/12 (remaining today: 9)
- Runtime today: 432.514 s
- LLM calls/tokens today: 3/1506

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-018
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
