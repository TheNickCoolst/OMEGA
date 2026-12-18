# Research Cycle 0009 - T-008: Spectral dimension of 2D causal sets

- Date (UTC): 2026-12-18T16:00:50+00:00
- Task: T-008 (priority 8)
- Status: **completed**
- Runtime: 15.254 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=299, fallbacks=0
- Report files: theory theories/T-008-spectral-dimension-of-2d-causal-sets.md; dashboard data rebuilt separately
- Next task: T-009 - Entanglement first law in a finite-dimensional toy model (implementation); prompt: `prompts/generated/T-009-entanglement-first-law-in-a-finite-dimensional-t.md`

## Objective

Extend T-005 to causal sets. Construct Poisson sprinklings of 2D Minkowski diamonds for several N, define a diffusion process on the causal order, and test whether the spectral dimension approaches 2 in an intermediate scale window.

## Equations

- Causal order: x < y iff t_y - t_x > |x_y - x_x|
- Sprinkling density rho = N / Vol(diamond)
- Return probability P(sigma) from the order-based walk or comparability graph Laplacian
- d_s = -2 d ln P / d ln sigma

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-CAUSAL-1: 2D causal sets show no stable spectral-dimension plateau near 2 for comparabili… | **NUMERICALLY_SUPPORTED** | Finite-size numerical statement about 2D Poisson causal sets and two specific graph-Laplacian walks at the te… | `65dc575f1fd602ab` |
| C-CAUSAL-2: Hypothesis H-010: 2D causal sets have spectral dimension 2 on a stable intermed… | **REFUTED** | Scoped hypothesis test for the comparability-graph and Hasse cover-graph walks at the tested N values and see… | `b12b63e6ab6dfb95` |

### C-CAUSAL-1 - 2D causal sets show no stable spectral-dimension plateau near 2 for comparability-graph or cover-graph walks

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For Poisson sprinklings of N points into a 2D Minkowski diamond (N = 150, 300, 600, 1200, 1500; seeds 20261218, 20261219, 20261220), the normalised-Laplacian heat-kernel spectral dimension d_s(sigma) of both the comparability graph and the Hasse cover graph has no contiguous sigma-window spanning a factor 2 in which local d_s stays inside [1.8, 2.2]. Local d_s is strongly scale-dependent; its mean peak grows from 5.74 to 9.43 (comparability) and from 3.98 to 6.33 (Hasse) across the tested N, the two walk definitions differ at every N, and fixed-window fits vary strongly with window choice. At N = 2400 a stochastic Lanczos estimate, validated for both walks at N = 600, continues the trend (peaks 10.17 and 6.80). Shuffled-time and degree-matched Erdos-Renyi controls show the same non-plateau behaviour.

**Assumptions:** Poisson sprinkling of N points in the unit time-extent 2D Minkowski diamond (u,v uniform in [0,1]; density rho=2N); Strict causal order x<y iff t_y - t_x > |x_y - x_x|, equivalent to strict 2D dominance in light-cone coordinates; Diffusion definitions: continuous-time random walk with normalised Laplacian of (a) comparability graph, (b) Hasse cover graph; d_s(sigma) = -2 d ln P / d ln sigma on a fixed grid sigma in [0.05, 100] (160 log-spaced points); plateau band [1.8, 2.2]; stable window requires a contiguous span of at least factor 3 in sigma; Fixed fit windows [0.3,1], [0.5,2], [1,3], [3,10]; fixed seeds and sizes; dense eigvalsh for N <= 1500; Lanczos validated at N=600 for both walks before use at N=2400

**Scope:** Finite-size numerical statement about 2D Poisson causal sets and two specific graph-Laplacian walks at the tested N values and seeds. It is not a theorem about continuum causal sets, other operators (e.g. Benincasa-Dowker), other N or seeds, or 4D causal sets.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_sprinkling_and_laplacian_structure | numeric | yes | All 15 sprinklings: product-order matrix on (u,v) equals Minkowski relation t_j - t_i > \|x_j - x_i\| exactly; Hasse edges are a subset of comparability edges; normalised Laplacian eigenvalues lie in [0, 2] with a singl… |
| numeric_no_plateau_comparability | numeric | yes | Comparability walk: across N=[150, 300, 600, 1200, 1500] and 3 seeds, the longest contiguous sigma range with local d_s in [1.8, 2.2] spans a factor 1.21 in sigma (threshold for a stable window is >= 3). |
| numeric_no_plateau_hasse | numeric | yes | Hasse cover walk: across N=[150, 300, 600, 1200, 1500] and 3 seeds, the longest contiguous sigma range with local d_s in [1.8, 2.2] spans a factor 1.21 in sigma (threshold for a stable window is >= 3). |
| numeric_peak_grows_comparability | numeric | yes | Comparability mean peak d_s grows from 5.741 at N=150 to 9.432 at N=1500 (increase 3.691). |
| numeric_peak_grows_hasse | numeric | yes | Hasse mean peak d_s grows from 3.981 at N=150 to 6.328 at N=1500 (increase 2.347). |
| numeric_definition_dependence | numeric | yes | Mean peak d_s differs between the two walks at every N; minimum difference 1.759 (at N=150). |
| numeric_window_sensitivity | numeric | yes | At N=1500 fixed-window fits vary strongly with the chosen window: comparability: [0.3-1]=1.130, [0.5-2]=2.126, [1-3]=3.523, [3-10]=7.970; Hasse: [0.3-1]=1.073, [0.5-2]=1.921, [1-3]=2.987, [3-10]=5.901. Spread across win… |
| numeric_seed_stability | numeric | yes | Largest seed-to-seed standard deviation of peak d_s over all N and both walks is 0.076 (3 fixed seeds), far smaller than the N-dependent trend and walk difference. |
| numeric_negative_controls_same_nonplateau_behaviour | numeric | yes | At N=600 seed 20261218: shuffled-time control peaks 7.897 (comparability, base 7.904) and 5.314 (Hasse, base 5.395); degree-matched Erdos-Renyi peaks 7.958 and 6.369. All controls are non-plateau (max factor 1.21); shuf… |
| numeric_lanczos_validation | numeric | yes | Deflated stochastic Lanczos (probes=32, steps=60) at N=600 agrees with dense eigenvalues for both walks: comparability peak 7.839 vs exact 7.904 (relative P error on sigma in [0.3, 10]: mean 0.0069, max 0.0411); Hasse p… |
| numeric_lanczos_large_N_trend | numeric | yes | Lanczos at N=2400 (seed 20261218): peak d_s 10.170 (comparability) and 6.803 (Hasse), both above the N=1500 dense means; plateau factors 1.15 and 1.15. |
| critic_scope_not_all_walks | critic | yes | Scope: tests only two undirected normalised-Laplacian walks (comparability graph and Hasse cover graph) on 2D Poisson causal sets at N in {150, 300, 600, 1200, 1500} with seeds 20261218, 20261219, 20261220 (dense eigval… |
| critic_negative_controls_and_window_abuse | critic | yes | Shuffled-time and degree-matched Erdos-Renyi controls reproduce non-plateau curves with similar peaks; the fixed-window fit [0.5,2] near 2 is a transient crossing of a strongly rising local d_s, while adjacent windows g… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `65dc575f1fd602abd7e722cb6a29296999d35cfd1d8cc417979aa45f3d49bf64`

### C-CAUSAL-2 - Hypothesis H-010: 2D causal sets have spectral dimension 2 on a stable intermediate window for the tested simple walks

**Status:** REFUTED

**Statement:** For 2D Poisson causal sets with N in {150, 300, 600, 1200, 1500} and seeds 20261218, 20261219, 20261220, at least one of the two tested order-based diffusion definitions (comparability-graph normalised Laplacian or Hasse-diagram cover-graph normalised Laplacian) has a stable intermediate-scale window in which the local spectral dimension d_s stays within [1.8, 2.2].

**Assumptions:** Same 2D Poisson sprinkling model and fixed N values, seeds, sigma grid and fit windows as C-CAUSAL-1; A stable window is a contiguous sigma range spanning at least a factor 3 (and, for the refutation test, at least factor 2) where local d_s stays in [1.8, 2.2]; Lanczos extension at N=2400 (seed 20261218) is supplementary and validated against dense eigenvalues at N=600 for both walks

**Scope:** Scoped hypothesis test for the comparability-graph and Hasse cover-graph walks at the tested N values and seeds (plus validated Lanczos N=2400). Refutation does not exclude other walk definitions, other N or seeds, or nonlocal causal-set operators.

**Engine reason:** engine: refuted by check 'critic_no_plateau_refutes_H010_for_tested_walks': H-010 is refuted for the two tested walks in the tested range: neither walk has a contiguous sigma window with d_s in [1.8, 2.2] spanning even a factor 2, the peak grows strongly with N, and the non-geometric controls show the same non-plateau behaviour. Scope is limited to these walks and N <= 2400; the result is a negative numerical result, not a theorem about all possible walks.

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_sprinkling_and_laplacian_structure | numeric | yes | All 15 sprinklings: product-order matrix on (u,v) equals Minkowski relation t_j - t_i > \|x_j - x_i\| exactly; Hasse edges are a subset of comparability edges; normalised Laplacian eigenvalues lie in [0, 2] with a singl… |
| numeric_no_plateau_comparability | numeric | yes | Comparability walk: across N=[150, 300, 600, 1200, 1500] and 3 seeds, the longest contiguous sigma range with local d_s in [1.8, 2.2] spans a factor 1.21 in sigma (threshold for a stable window is >= 3). |
| numeric_no_plateau_hasse | numeric | yes | Hasse cover walk: across N=[150, 300, 600, 1200, 1500] and 3 seeds, the longest contiguous sigma range with local d_s in [1.8, 2.2] spans a factor 1.21 in sigma (threshold for a stable window is >= 3). |
| numeric_peak_grows_comparability | numeric | yes | Comparability mean peak d_s grows from 5.741 at N=150 to 9.432 at N=1500 (increase 3.691). |
| numeric_peak_grows_hasse | numeric | yes | Hasse mean peak d_s grows from 3.981 at N=150 to 6.328 at N=1500 (increase 2.347). |
| numeric_definition_dependence | numeric | yes | Mean peak d_s differs between the two walks at every N; minimum difference 1.759 (at N=150). |
| numeric_window_sensitivity | numeric | yes | At N=1500 fixed-window fits vary strongly with the chosen window: comparability: [0.3-1]=1.130, [0.5-2]=2.126, [1-3]=3.523, [3-10]=7.970; Hasse: [0.3-1]=1.073, [0.5-2]=1.921, [1-3]=2.987, [3-10]=5.901. Spread across win… |
| numeric_seed_stability | numeric | yes | Largest seed-to-seed standard deviation of peak d_s over all N and both walks is 0.076 (3 fixed seeds), far smaller than the N-dependent trend and walk difference. |
| numeric_negative_controls_same_nonplateau_behaviour | numeric | yes | At N=600 seed 20261218: shuffled-time control peaks 7.897 (comparability, base 7.904) and 5.314 (Hasse, base 5.395); degree-matched Erdos-Renyi peaks 7.958 and 6.369. All controls are non-plateau (max factor 1.21); shuf… |
| numeric_lanczos_validation | numeric | yes | Deflated stochastic Lanczos (probes=32, steps=60) at N=600 agrees with dense eigenvalues for both walks: comparability peak 7.839 vs exact 7.904 (relative P error on sigma in [0.3, 10]: mean 0.0069, max 0.0411); Hasse p… |
| numeric_lanczos_large_N_trend | numeric | yes | Lanczos at N=2400 (seed 20261218): peak d_s 10.170 (comparability) and 6.803 (Hasse), both above the N=1500 dense means; plateau factors 1.15 and 1.15. |
| critic_no_plateau_refutes_H010_for_tested_walks | critic | yes (refutes) | H-010 is refuted for the two tested walks in the tested range: neither walk has a contiguous sigma window with d_s in [1.8, 2.2] spanning even a factor 2, the peak grows strongly with N, and the non-geometric controls s… |
| critic_scope_not_all_walks | critic | yes | Scope: tests only two undirected normalised-Laplacian walks (comparability graph and Hasse cover graph) on 2D Poisson causal sets at N in {150, 300, 600, 1200, 1500} with seeds 20261218, 20261219, 20261220 (dense eigval… |
| critic_negative_controls_and_window_abuse | critic | yes | Shuffled-time and degree-matched Erdos-Renyi controls reproduce non-plateau curves with similar peaks; the fixed-window fit [0.5,2] near 2 is a transient crossing of a strongly rising local d_s, while adjacent windows g… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `b12b63e6ab6dfb9530693bf30df952ee474a5e81a2926524be06d8a392b0813c`


## Critic audit

- Total issues: 0
- Refuted claims: C-CAUSAL-2

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-CAUSAL-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-CAUSAL-2 | REFUTED | REFUTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 299
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Causal order: x < y iff t_y - t_x > |x_y - x_x|
- Sprinkling density rho = N / Vol(diamond)
- Return probability P(sigma) from the order-based walk or comparability graph Laplacian
- d_s = -2 d ln P / d ln sigma
- Two-dimensional causal sets with a suitable order-based walk have spectral dimension 2 in an intermediate window.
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

- Runtime: 15.194 s; max RSS: 436280 KB
- Notes: within targets: runtime 15.19s, max RSS 436280 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- F-002 **REFUTED**: Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets - Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Next ideas and open questions

- Test the nonlocal Benincasa-Dowker causal-set d'Alembertian heat kernel on 2D causal sets (new task; different operator).
- Test order-weighted or directed diffusion definitions on 2D causal sets and compare with the graph-Laplacian null result.

## Resource usage

- Daily cycles: 9/12 (remaining today: 3)
- Runtime today: 19.154 s
- LLM calls/tokens today: 8/2252

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-008
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
