# Research Cycle 0017 - T-013: Finite-size scaling and negative controls for the random-unitary Page curve

- Date (UTC): 2026-12-20T14:15:10+00:00
- Task: T-013 (priority 13)
- Status: **completed**
- Runtime: 3.296 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=387, fallbacks=0
- Report files: theory theories/T-013-finite-size-scaling-and-negative-controls-for-th.md; dashboard data rebuilt separately
- Next task: T-014 - Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation (implementation); prompt: `prompts/generated/T-014-subsystem-resolved-entropies-and-scrambling-diag.md`

## Objective

Extend T-012 by measuring how the random-unitary Page curve and its peak entropy deficit scale with Hilbert-space dimension N=16,32,64,128, and compare against a monotonic non-unitary emission control to identify which toy assumptions produce the turnover.

## Equations

- N = d^K with d=2 and K=4,5,6,7 (N=16,32,64,128)
- Page time k_P = K/2 with dim B_k = dim R_k = sqrt(N)
- S_R(k) = -Tr rho_R ln rho_R; mean and standard error over fixed seeds
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-3: Finite-size scaling of the random-unitary Page curve matches the exact Page ave… | **NUMERICALLY_SUPPORTED** | Numerical finite-size statement for the tested random-unitary toy model at N=16,32,64,128, d=2, K=4,5,6,7 and… | `75bef3dd98f2f270` |
| C-PAGE-4: A non-unitary reset control removes the toy Page turnover and fails to recover … | **NUMERICALLY_SUPPORTED** | Deliberately non-unitary negative control in a finite-dimensional toy model only. It shows that destroying th… | `c5c7dc577ea4cd75` |

### C-PAGE-3 - Finite-size scaling of the random-unitary Page curve matches the exact Page average within the tested model

**Status:** NUMERICALLY_SUPPORTED

**Statement:** For N=16,32,64,128 (d=2, K=4,5,6,7) with 64 fixed seeds and exact dense entropies, the central observed deficit agrees with the exact Haar Page-average deficit S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n) for m<=n: K=4 (N=16, central steps [2]): S=0.9047+-0.0153, bound=1.3863, observed deficit=0.4816, exact Page deficit=0.4639, residual=+0.0177 (z=+1.15); K=5 (N=32, central steps [2, 3]): S=1.1653+-0.0070, bound=1.3863, observed deficit=0.2210, exact Page deficit=0.2332, residual=-0.0121 (z=-1.74); K=6 (N=64, central steps [3]): S=1.5850+-0.0072, bound=2.0794, observed deficit=0.4945, exact Page deficit=0.4909, residual=+0.0036 (z=+0.50); K=7 (N=128, central steps [3, 4]): S=1.8295+-0.0038, bound=2.0794, observed deficit=0.2499, exact Page deficit=0.2458, residual=+0.0041 (z=+1.10). The maximum absolute deficit residual is 0.0177 (threshold 0.03) and the maximum |z| is 1.74 (threshold 3.0). The absolute residual decreases in the two-point parity comparisons: even K ([0.0177, 0.0036], decreasing=True) and odd K ([0.0121, 0.0041], decreasing=True); this is a finite-size observation only, with no asymptotic trend claimed. Every seed turns over at a central step, with maximum final entropy 5.77e-15 and maximum Schmidt-bound violation 5.77e-15. A deterministic rerun matches all scaling mean curves, central deficits and reset-control mean curves/purities to <= 1e-12. For odd K the Page crossing lies between the two central steps; the central entropy is the average of those two steps and the bound is ln(2^floor(K/2)). This is a NUMERICALLY_SUPPORTED finite-size toy-model result only.

**Assumptions:** Finite-dimensional random-unitary toy model: N=d^K with d=2 and K=4,5,6,7 (N=16,32,64,128); B_0 starts pure |0...0> and radiation starts empty; At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{K-k}; an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins radiation, and B_k is traced out; Fixed seeds are 20261220..20261283 (64 seeds); mean and standard error use sample standard deviation with ddof=1; Exact dense diagonalization of Schmidt spectra is used for all N<=128; no approximation is required; For even K the central step is k=K/2 with dim B=dim R=2^{K/2}; for odd K the two central steps k=floor(K/2) and k=ceil(K/2) are averaged and the bound is min(dim B, dim R) ln 2 = ln(2^floor(K/2)); Predeclared numerical thresholds: maximum |deficit residual| <= 0.03, maximum |z| <= 3.0, relative SEM <= 10%

**Scope:** Numerical finite-size statement for the tested random-unitary toy model at N=16,32,64,128, d=2, K=4,5,6,7 and 64 fixed seeds only. The exact Page average is used as a finite-size reference; no asymptotic limit beyond N=128, no scaling exponent extrapolation, and no physical Hawking radiation, black-hole geometry, quantum-gravity or information-paradox claim is made. Physical relevance H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_scaling_turnover_all_sizes | numeric | yes | For N in [16, 32, 64, 128] (K=[4, 5, 6, 7]) with 64 fixed seeds, every seed turns over at a central step, rises monotonically before and falls monotonically after the peak, and ends at entropy <= 5.77e-15; maximum Schmi… |
| numeric_scaling_standard_errors | numeric | yes | Mean and standard error over 64 fixed seeds for each N: N=16: 0.9047+-0.0153 (relative SEM 1.69%); N=32: 1.1653+-0.0070 (relative SEM 0.60%); N=64: 1.5850+-0.0072 (relative SEM 0.45%); N=128: 1.8295+-0.0038 (relative SE… |
| numeric_page_prediction_agreement | numeric | yes | Observed central deficit vs exact Page average S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n): K=4 (N=16): central S=0.9047+-0.0153, deficit=0.4816, Page deficit=0.4639, residual=+0.0177 (z=+1.15); K=5 (N=32): central S=1.16… |
| numeric_deficit_residual_decrease | numeric | yes | Two-point comparison per parity: absolute deficit residual decreases along even K [0.017651805159658474, 0.0035634460642819388] (decreasing=True) and along odd K [0.012133165642444821, 0.004145653926137083] (decreasing=… |
| numeric_deterministic_rerun | numeric | yes | A second deterministic run with the same seeds, sizes and control reproduces all scaling mean curves and central deficits (max differences 0.00e+00, 0.00e+00) and the reset-control mean entropy/purity curves (max differ… |
| numeric_scaling_global_purity_unitarity | numeric | yes | Across all sizes and seeds: max \|\|U^dag U-I\|\|=2.11e-15, max global unitarity error=2.11e-15, max norm error=6.66e-16, max purity error=2.78e-15, max \|S_R-S_B\|=5.77e-15, minimum eigenvalue=-6.91e-16. |
| critic_scaling_scope | critic | yes | Finite-size scaling is tested only for N=16,32,64,128 (d=2, K=4,5,6,7) with 64 fixed seeds and exact dense diagonalization. For odd K the Page crossing lies between the two central steps; the central entropy is the aver… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `75bef3dd98f2f2706c551405972dc71b1c32e7389b39d87962218158e93fb09d`

### C-PAGE-4 - A non-unitary reset control removes the toy Page turnover and fails to recover global purity

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the non-unitary reset control at N=64, K=6, d=2 with 64 fixed seeds, the same Haar-random unitaries act on the current black-hole factor, but after each emission the remaining black hole is reset to pure |0...0>. The mean radiation entropy curve is [0.0, 0.6703452753137582, 1.320586298568446, 1.933050733496993, 2.4486657177206426, 2.7822155077380044, 2.782215507738004] with standard errors [0.0, 0.002487582931521202, 0.0046940257540414145, 0.008459254724959132, 0.016048867449038436, 0.025397718656531686, 0.025397718656531676]: it is monotone non-decreasing for all 64 seeds (True), turnover seeds=0/64, and final mean entropy is 2.7822 +- 0.0254. The final global purity has mean 0.0865, minimum 0.0424 and maximum 0.1332, with maximum purity error 0.9576 (threshold > 0.5); the final mean purity is below 0.2 and the final maximum purity is below 0.5. Individual Haar unitaries remain unitary to 1.55e-15, so the loss of purity and the absence of turnover come from the reset, not from numerical non-unitarity of U_k. A deterministic rerun matches the control mean entropy and purity curves to <= 1e-12. This is a NUMERICALLY_SUPPORTED negative-control result only.

**Assumptions:** Same N=64, K=6, d=2 Haar-unitary sequence and 64 fixed seeds as the T-013 scaling model at K=6; After each emission the remaining black-hole factor B_k is reset to the pure state |0...0>; this is an explicitly non-unitary operation; Radiation density matrix is propagated as rho_R(k)=rho_R(k-1) (x) rho_E(k) because the reset destroys correlations between the remaining black hole and prior radiation; Final global purity after reset is Tr(rho_R(K)^2); exact dense diagonalization is used; Predeclared control thresholds: zero turnover seeds, final mean entropy > 2.0, final maximum purity < 0.5, final mean purity < 0.2, maximum purity error > 0.5

**Scope:** Deliberately non-unitary negative control in a finite-dimensional toy model only. It shows that destroying the correlations between the remaining black hole and radiation removes the turnover and purity recovery in this toy model. It is not a physical model of black-hole evaporation, does not claim that nature is non-unitary, and does not resolve or support any claim about the information paradox; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_control_fails_turnover | numeric | yes | Non-unitary reset control at N=64, K=6, 64 seeds: mean entropy curve [0.0, 0.6703452753137582, 1.320586298568446, 1.933050733496993, 2.4486657177206426, 2.7822155077380044, 2.782215507738004] is monotone non-decreasing … |
| numeric_control_fails_purity_recovery | numeric | yes | Reset control final global purity: mean 0.0865, minimum 0.0424, maximum 0.1332; maximum purity error 0.9576 (threshold > 0.5). Individual Haar unitaries remain unitary to 1.55e-15, so the purity loss comes from the non-… |
| numeric_control_standard_errors | numeric | yes | Reset control over 64 fixed seeds: final entropy 2.7822+-0.0254 (relative SEM 0.91%); all standard errors finite and non-negative. |
| numeric_deterministic_rerun | numeric | yes | A second deterministic run with the same seeds, sizes and control reproduces all scaling mean curves and central deficits (max differences 0.00e+00, 0.00e+00) and the reset-control mean entropy/purity curves (max differ… |
| critic_control_scope | critic | yes | The reset control is deliberately non-unitary: after each emission the remaining black hole is reset to a pure state, destroying its entanglement with radiation. It tests that unitary correlations are necessary for the … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `c5c7dc577ea4cd751249cc5a90f8a7b84e3c3f4a3a906310517403bed7093bec`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-4 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 387
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- N = d^K with d=2 and K=4,5,6,7 (N=16,32,64,128)
- Page time k_P = K/2 with dim B_k = dim R_k = sqrt(N)
- S_R(k) = -Tr rho_R ln rho_R; mean and standard error over fixed seeds
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2
- The random-unitary toy Page curve and its peak entropy deficit approach stable large-N scaling, while non-unitary or fixed-partition emission fails to reproduce the turnover.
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

- Runtime: 3.229 s; max RSS: 139520 KB
- Notes: within targets: runtime 3.23s, max RSS 139520 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Study subsystem-resolved entropies and scrambling diagnostics in the random-unitary evaporation toy model without claiming physical Hawking radiation.
- Test asymptotic scaling of the Page deficit for N=256,512 with matrix-free or Lanczos methods and alternative controls.
- Compare random-unitary emission with a thermal or greybody-inspired emission model as a toy, keeping physical interpretation HYPOTHESIS.

## Resource usage

- Daily cycles: 3/12 (remaining today: 9)
- Runtime today: 3.840 s
- LLM calls/tokens today: 3/1132

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-013
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
