# Research Cycle 0016 - T-012: Toy Page curve from random-unitary black-hole evaporation

- Date (UTC): 2026-12-20T13:27:58+00:00
- Task: T-012 (priority 12)
- Status: **completed**
- Runtime: 0.320 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=374, fallbacks=0
- Report files: theory theories/T-012-toy-page-curve-from-random-unitary-black-hole-ev.md; dashboard data rebuilt separately
- Next task: T-013 - Finite-size scaling and negative controls for the random-unitary Page curve (implementation); prompt: `prompts/generated/T-013-finite-size-scaling-and-negative-controls-for-th.md`

## Objective

Simulate a toy black hole that evaporates by random unitaries into a radiation system. Verify that the entanglement entropy of radiation follows a Page curve, and state clearly what the toy model does and does not say about the information paradox.

## Equations

- Initial state on B x R with dim B = dim R = N
- Random unitary U on B x R, trace out B at each step
- S(radiation) = -Tr rho_R ln rho_R
- Page time: S_R peaks when dim(remaining B) ~ dim(R), then decreases toward 0

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-1: Radiation entanglement entropy in the random-unitary toy model follows a Page-l… | **NUMERICALLY_SUPPORTED** | Numerical statement for one finite-dimensional random-unitary toy model at N=64, K=6 qubits and 24 fixed seed… | `55bb1cdfac5b3309` |
| C-PAGE-2: The global toy evolution remains unitary and pure, and radiation and black-hole… | **NUMERICALLY_SUPPORTED** | Numerical verification of unitarity, norm preservation, global purity and the Schmidt complement identity in … | `689935c7d32f407a` |

### C-PAGE-1 - Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional toy model with N=64=2^6 and 24 fixed seeds, the radiation entanglement entropy S_R(k) averaged over seeds rises from 0 at k=0 to a maximum of 1.5874 +- 0.0104 at k=3 and falls to 2.90e-15 at complete evaporation k=6. The mean curve for k=0..6 is [0.0000 +- 0.0000, 0.6694 +- 0.0041, 1.2604 +- 0.0090, 1.5874 +- 0.0104, 1.2650 +- 0.0073, 0.6680 +- 0.0033, 0.0000 +- 0.0000]. Every one of the 24 seeds has its maximum at k=3 and turns over, rising monotonically before and falling monotonically after the peak. At the Page time k=3 the remaining black-hole dimension equals the radiation dimension, 8=8=sqrt(N), at emitted fraction 0.5. Each curve obeys the Schmidt bound 0 <= S_R(k) <= min(k,K-k) ln 2 with maximum violation 3.22e-15. This is a NUMERICALLY_SUPPORTED toy-model result only.

**Assumptions:** Finite-dimensional toy Hilbert space: N=64=2^6; black hole B_0 has dimension N and starts in the pure state |0...0>, radiation starts empty (a pure product spectator register of dimension N would not change any entropy); At step k=1..6 the current black-hole factor is split as B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{6-k}; an independent Haar-random unitary U_k acts on B_{k-1}; E_k is appended to the radiation and B_k is traced out to form rho_R(k); Haar unitaries are generated from the QR decomposition of complex Ginibre matrices with diagonal phase removal; fixed seeds are 20261220..20261243 (24 seeds); Von Neumann entropies use exact dense diagonalization of the reduced density matrices (Schmidt spectra) for N<=64; no Lanczos approximation is needed at this dimension; Mean and standard error are computed over the 24 fixed seeds with sample standard deviation and ddof=1

**Scope:** Numerical statement for one finite-dimensional random-unitary toy model at N=64, K=6 qubits and 24 fixed seeds. It shows that unitary Haar-random emission with a shrinking black-hole factor yields a Page-like entropy turnover and recovery to zero. It does not model a physical black hole, metric, horizon, Hawking temperature, greybody factors or semiclassical radiation, does not derive the Page curve from quantum gravity, and does not resolve the black-hole information paradox. H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_page_curve_turnover | numeric | yes | Over 24 fixed seeds the mean radiation entropy S_R(k) rises from 0 at k=0 to a maximum of 1.5874 +- 0.0104 at k=3, then falls to 2.90e-15 at k=6; all 24/24 seeds have their maximum at k=3 and turn over, with monotone ri… |
| numeric_page_time_dimension_match | numeric | yes | At the mean peak k=3 the remaining black-hole dimension is 8 and the radiation dimension is 8; both equal sqrt(N)=8 for N=64=2^6 at emitted fraction 0.5. |
| numeric_seed_average_standard_error | numeric | yes | Mean and standard error over 24 fixed seeds: peak entropy 1.5874 +- 0.0104 (relative SEM 0.65%, threshold <= 10%); all standard errors are finite and non-negative. |
| numeric_entropy_schmidt_bound | numeric | yes | Every seed and step satisfies 0 <= S_R(k) <= min(k,K-k) ln 2 within tolerance: maximum bound violation 3.22e-15; dense eigenvalue and SVD Schmidt entropies agree within 3.22e-15. |
| critic_toy_model_scope | critic | yes | Toy-model assumptions: finite-dimensional Hilbert space N=64 split sequentially into six emitted qubits; each step applies an independent Haar-random unitary on the remaining black-hole factor and traces out the remaini… |
| critic_no_information_paradox_resolution | critic | yes | The toy model shows only that unitary random emission with a shrinking black-hole factor produces a Page-like entropy turnover and recovery to zero. It does not prove that physical black-hole evaporation is unitary, doe… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `55bb1cdfac5b33096c33d6bff4235cdf8eee472086a2d760a0af5c1231575156`

### C-PAGE-2 - The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step

**Status:** NUMERICALLY_SUPPORTED

**Statement:** Across 24 seeds and 6 emission steps (144 random unitaries), the maximum deviation ||U_k^dag U_k - I||_max is 1.55e-15 and the global operator G_k=U_k (x) I_R deviates from unitarity by at most 1.33e-15. The pure global state keeps norm error <= 5.55e-16, total density-matrix trace error <= 1.11e-15, and purity error |Tr(rho_tot^2)-1| <= 2.11e-15, well below the 1e-10 abort threshold. The reduced states rho_R and rho_B are Hermitian (max residual 0.00e+00), trace-normalized (max error 1.11e-15), positive within tolerance (minimum eigenvalue -4.99e-16), and satisfy |S_R(k)-S_B(k)| <= 3.22e-15 at every step, as required for a pure bipartite state.

**Assumptions:** Same finite-dimensional random-unitary toy model, fixed seeds and Haar ensemble as C-PAGE-1; Double-precision dense linear algebra: QR Haar unitaries, explicit global operators G_k=U_k (x) I_R, outer-product total density matrix rho_tot=|psi><psi|, and symmetric reduced density matrices; Predeclared tolerances: unitary error <= 1e-12, state norm and trace error <= 1e-12, global purity error <= 1e-10, entropy complement identity <= 1e-10

**Scope:** Numerical verification of unitarity, norm preservation, global purity and the Schmidt complement identity in the finite-dimensional toy Hilbert space only. It is not a proof of unitarity of physical black-hole evaporation, not a continuum or quantum-gravity result, and not evidence that the information paradox is resolved.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_unitarity | numeric | yes | Across 144 Haar-random unitaries, max \|\|U_k^dag U_k - I\|\| = 1.55e-15 and max \|\|G_k^dag G_k - I\|\| = 1.33e-15 for G_k = U_k (x) I_R; maximum state-norm deviation 5.55e-16. |
| numeric_global_purity | numeric | yes | Global pure-state density matrix rho_tot = \|psi><psi\| stays normalized: maximum \|Tr(rho_tot^2) - 1\| = 2.11e-15 (abort threshold 1e-10) and maximum \|Tr(rho_tot) - 1\| = 1.11e-15. |
| numeric_complement_entropy_and_reduced_states | numeric | yes | Reduced states rho_R and rho_B are Hermitian (max residual 0.00e+00), trace-normalized (max error 1.11e-15), positive within tolerance (minimum eigenvalue -4.99e-16), and satisfy max \|S_R - S_B\| = 3.22e-15 at every st… |
| critic_toy_model_scope | critic | yes | Toy-model assumptions: finite-dimensional Hilbert space N=64 split sequentially into six emitted qubits; each step applies an independent Haar-random unitary on the remaining black-hole factor and traces out the remaini… |
| critic_no_information_paradox_resolution | critic | yes | The toy model shows only that unitary random emission with a shrinking black-hole factor produces a Page-like entropy turnover and recovery to zero. It does not prove that physical black-hole evaporation is unitary, doe… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `689935c7d32f407a2af9e6c42b1e96bd5e34f7b8278447a258ad6a008942f34b`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 374
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Initial state on B x R with dim B = dim R = N
- Random unitary U on B x R, trace out B at each step
- S(radiation) = -Tr rho_R ln rho_R
- Page time: S_R peaks when dim(remaining B) ~ dim(R), then decreases toward 0
- Unitary evaporation of a finite-dimensional black hole produces a Page curve for the radiation entanglement entropy.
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

- Runtime: 0.256 s; max RSS: 138044 KB
- Notes: within targets: runtime 0.26s, max RSS 138044 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Test finite-size scaling of the random-unitary Page curve and the peak entropy deficit for N=16,32,64,128 with fixed seeds and standard errors.
- Compare unitary random-unitary evaporation with a non-unitary or fixed-partition monotonic emission control to identify which assumptions produce the turnover.
- Study subsystem-resolved entropies and scrambling diagnostics in the toy model without claiming physical Hawking radiation.

## Resource usage

- Daily cycles: 2/12 (remaining today: 10)
- Runtime today: 0.544 s
- LLM calls/tokens today: 2/745

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-012
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
