# Research Cycle 0005 - T-005: Spectral dimension of discrete toy geometries

- Date (UTC): 2026-12-18T15:14:21+00:00
- Task: T-005 (priority 5)
- Status: **completed**
- Runtime: 1.707 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=248, fallbacks=0
- Report files: theory theories/T-005-spectral-dimension-of-discrete-toy-geometries.md; dashboard data rebuilt separately
- Next task: T-006 - Global Noether current and local U(1) gauge invariance (executable); prompt: `prompts/generated/T-006-global-noether-current-and-local-u-1-gauge-invar.md`

## Objective

Validate the heat-kernel spectral dimension estimator on periodic lattices in d=2,3,4, study finite-size convergence, and run a negative control on Erdos-Renyi random graphs.

## Equations

- P(sigma) = (1/N) sum_i exp(-sigma mu_i)
- d_s = -2 d ln P(sigma) / d ln sigma
- lattice Laplacian eigenvalues mu_k = (2/d) sum_j (1 - cos k_j)

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-SD-1: On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 with… | **NUMERICALLY_SUPPORTED** | Toy discrete geometry; validates the estimator, not a quantum gravity model. | `c4a37d2181a4f3b2` |
| C-SD-2: An Erdos-Renyi random graph has no stable finite spectral dimension under the s… | **NUMERICALLY_SUPPORTED** | Negative control for non-geometric graphs; finite N=1200. | `02651a41cb7e6149` |

### C-SD-1 - On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 within finite-size bias and converges toward d under refinement

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For the continuous-time random walk on a d-dimensional periodic lattice with normalised Laplacian eigenvalues mu_k = (2/d) sum_j (1-cos k_j), P(sigma) = mean_k exp(-sigma mu_k) and d_s = -2 d ln P/d ln sigma. In the window sigma in [10, L^2/25]: d=2 L=128 gives d_s=2.0097; d=3 L=48 gives 3.0446; d=4 L=28 gives 4.1340. For d=4, refinement L=20,24,28 decreases the deviation monotonically toward 0.

**Assumptions:** Finite periodic lattice; Intermediate diffusion window 1 << sigma << L^2; Continuous-time random walk

**Scope:** Toy discrete geometry; validates the estimator, not a quantum gravity model.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_lattice_d2 | numeric | yes | d=2, L=128: d_s=2.0097 +- 0.0007 over sigma in [10.0, 655.36]; relative deviation from d: +0.48% |
| numeric_lattice_d3 | numeric | yes | d=3, L=48: d_s=3.0446 +- 0.0020 over sigma in [10.0, 92.16]; relative deviation from d: +1.49% |
| numeric_lattice_d4 | numeric | yes | d=4, L=28: d_s=4.1340 +- 0.0040 over sigma in [10.0, 31.36]; relative deviation from d: +3.35% |
| numeric_convergence_d4 | numeric | yes | d=4 deviations for L=[20, 24, 28]: [0.0428, 0.0394, 0.0335] (monotone toward 4: True) |
| numeric_convergence_d3 | numeric | yes | d=3 deviations for L=[24, 32, 48]: [0.028, 0.0211, 0.0149] |
| critic_finite_size_window | critic | yes | pushing the fit window to sigma in [400,1500] on a 32x32 torus (beyond L^2) drives d_s to 0.001 (deviation 1.999). The estimator is only valid in the intermediate window 1 << sigma << L^2. |
| critic_lattice_scope | critic | yes | Lattice results validate the estimator and show that a stable finite spectral dimension is a geometric signature. They are not evidence for any specific model of quantum gravity and do not derive spacetime. |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `c4a37d2181a4f3b2f017387bd1bed9d3ccc0551a280432936e6254b07326af86`

### C-SD-2 - An Erdos-Renyi random graph has no stable finite spectral dimension under the same estimator

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For a random graph with N=1200 and mean degree about 10, d_s computed on windows [0.3,1], [1,3], [3,10], [10,30] varies by more than 0.25 and does not approach a stable plateau.

**Assumptions:** Erdos-Renyi graph G(N,p); Normalised Laplacian eigenvalues via dense eigvalsh; Seed 20261218

**Scope:** Negative control for non-geometric graphs; finite N=1200.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_er_no_stable_dimension | numeric | yes | Erdos-Renyi graph N=1200, mean degree 10.07: d_s across windows [1.073, 2.914, 6.252, 1.145]; spread 5.178 > 0.25 |
| numeric_er_no_plateau | numeric | yes | d_s across windows [[0.3, 1.0], [1.0, 3.0], [3.0, 10.0], [10.0, 30.0]] is [1.073, 2.914, 6.252, 1.145]; it rises to 6.252 then collapses, with no stable plateau |
| critic_er_scope | critic | yes | Erdos-Renyi graphs have no manifold structure. The absence of a stable spectral dimension is a negative control: the estimator detects geometry, but this does not prove that every non-geometric discrete structure is phy… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `02651a41cb7e61493b48c84c1d4d31e79c22e2d6ced1db9caaa29ec7eb0e89ec`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-SD-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-SD-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 248
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- P(sigma) = (1/N) sum_i exp(-sigma mu_i)
- d_s = -2 d ln P(sigma) / d ln sigma
- lattice Laplacian eigenvalues mu_k = (2/d) sum_j (1 - cos k_j)
- A stable finite spectral dimension is a signature of manifold-like discrete geometry.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 3
- Verification methods: 5
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 1.637 s; max RSS: 186568 KB
- Notes: within targets: runtime 1.64s, max RSS 186568 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Apply the estimator to 2D causal sets and causal-set-inspired graphs (T-008, proposed).
- Test diffusion on a fractal such as the Sierpinski gasket to validate non-integer spectral dimensions.

## Resource usage

- Daily cycles: 5/12 (remaining today: 7)
- Runtime today: 2.936 s
- LLM calls/tokens today: 5/1272

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-005
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
