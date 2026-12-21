# Research Cycle 0019 - T-015: Asymptotic Page-deficit scaling and alternative emission controls

- Date (UTC): 2026-12-20T23:06:23+00:00
- Task: T-015 (priority 15)
- Status: **completed**
- Runtime: 7.948 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=391, fallbacks=0
- Report files: theory theories/T-015-asymptotic-page-deficit-scaling-and-alternative.md; dashboard data rebuilt separately
- Next task: T-016 - Greybody-suppressed emission control and tripartite information in the toy Page model (implementation); prompt: `prompts/generated/T-016-greybody-suppressed-emission-control-and-tripart.md`

## Objective

Extend the random-unitary Page-curve program toward larger Hilbert-space dimensions N=256,512 with matrix-free or Lanczos entropy methods and compare additional emission controls (for example thermal/greybody-inspired or fixed-partition toy emission), while keeping every claim strictly within the toy model and zero-cost limits.

## Equations

- N = d^K with d=2 and K=8,9 (N=256,512); Page time k_P = K/2
- S_R(k) = -Tr rho_R ln rho_R; Schmidt spectrum from singular values of psi_k (B_k x R_k)
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2
- Control: fixed-partition or thermal/greybody-inspired toy emission with explicit assumptions

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-7: Matrix-free Lanczos entropy confirms the finite-size Page-deficit trend at N=25… | **NUMERICALLY_SUPPORTED** | Numerical finite-size statement for the tested random-unitary toy model at N=16..512 (d=2, K=4..9) and 64 fix… | `b0083bd8cf453f12` |
| C-PAGE-8: The fixed-partition unitary control preserves purity and unitarity but produces… | **NUMERICALLY_SUPPORTED** | Deliberately restricted unitary control in the finite-dimensional toy model only. It shows that unitary evolu… | `3ae3c1ebd959c62b` |

### C-PAGE-7 - Matrix-free Lanczos entropy confirms the finite-size Page-deficit trend at N=256,512

**Status:** NUMERICALLY_SUPPORTED

**Statement:** Extending the random-unitary toy model to N=16..512 (d=2, K=4..9) with 64 fixed seeds, matrix-free state propagation and full-basis Lanczos reduced-state entropies, the central observed entropy deficit agrees with the exact Haar Page-average deficit S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n): for the new large-N rows K=8 (N=256, central steps [4]): S=2.2716+-0.0044, bound=2.7726, observed deficit=0.5010, exact Page deficit=0.4977, residual=+0.0033 (z=+0.75); K=9 (N=512, central steps [4, 5]): S=2.5244+-0.0019, bound=2.7726, observed deficit=0.2482, exact Page deficit=0.2489, residual=-0.0008 (z=-0.39); maximum |residual| at N=256,512 is 0.0033 and maximum |z| is 0.75 (thresholds 0.03 and 3.0). Across the full K=4..9 trend K=4 (N=16): S=0.9047+-0.0153, residual=+0.0177 (z=+1.15); K=5 (N=32): S=1.1653+-0.0070, residual=-0.0121 (z=-1.74); K=6 (N=64): S=1.5850+-0.0072, residual=+0.0036 (z=+0.50); K=7 (N=128): S=1.8295+-0.0038, residual=+0.0041 (z=+1.10); K=8 (N=256): S=2.2716+-0.0044, residual=+0.0033 (z=+0.75); K=9 (N=512): S=2.5244+-0.0019, residual=-0.0008 (z=-0.39); the absolute residual decreases along even K=4,6,8 ([0.0177, 0.0036, 0.0033], decreasing=True) and along odd K=5,7,9 ([0.0121, 0.0041, 0.0008], decreasing=True). The matrix-free Lanczos entropies agree with the dense simulator at N=16..128 for all 64 seeds and all steps on both reduced states (K=4 (N=16): max |dS| <= 1e-10; K=5 (N=32): max |dS| <= 1e-10; K=6 (N=64): max |dS| <= 1e-10; K=7 (N=128): max |dS| <= 1e-10; maximum difference <= 1e-10), every seed turns over at a central step with final entropy <= 1e-10 and maximum Schmidt-bound violation <= 1e-10, and numerical checks give max ||U^dag U-I|| <= 1e-12, max state-norm error <= 1e-12, max |S_B-S_R| <= 1e-10; a deterministic rerun matches all mean curves to <= 1e-12. This is a NUMERICALLY_SUPPORTED finite-size toy-model result only; no asymptotic exponent beyond N=512 is claimed.

**Assumptions:** Finite-dimensional random-unitary toy model: N=d^K with d=2 and K=4..9 (N=16..512); B_0 starts pure |0...0> and radiation starts empty; At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{K-k}; an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins radiation, and B_k is traced out; Fixed seeds are 20261220..20261283 (64 seeds); mean and standard error use sample standard deviation with ddof=1; Matrix-free state propagation: psi_k is stored as a (dim B_k, dim R_k) matrix and updated by u @ psi_k without forming global N x N operators or the total density matrix; Reduced-state entropy and purity from full-basis Lanczos tridiagonalization of rho_B and rho_R as matrix-free linear operators, with two-pass reorthogonalization, deterministic random start vectors and tolerance 1e-12; zero eigenvalues outside the Krylov space do not change trace or entropy; Dense cross-check at K=4..7 (N=16..128) uses simulate_seed for all 64 seeds and both reduced states; matrix-free and dense runs consume the same seeded Haar stream; For even K the central step is k=K/2 with dim B=dim R=2^{K/2}; for odd K the two central steps k=floor(K/2) and k=ceil(K/2) are averaged and the bound is ln(2^floor(K/2)); Predeclared numerical thresholds: maximum |deficit residual| <= 0.03, maximum |z| <= 3.0, relative SEM <= 10%, dense/Lanczos difference <= 1e-10

**Scope:** Numerical finite-size statement for the tested random-unitary toy model at N=16..512 (d=2, K=4..9) and 64 fixed seeds only. 'Asymptotic' refers only to the added larger dimensions N=256,512; no asymptotic limit, extrapolated scaling exponent, continuum result, physical Hawking radiation, black-hole geometry, quantum-gravity or information-paradox claim is made. H-023 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_lanczos_dense_crosscheck | numeric | yes | Matrix-free Lanczos entropies agree with the dense T-012/T-013 simulator (simulate_seed) for K=[4, 5, 6, 7] (N=16,32,64,128) and 64 fixed seeds on both rho_B and rho_R at every step: K=4 (N=16): max \|dS\| <= 1e-10; K=5… |
| numeric_large_n_page_deficit | numeric | yes | Large-N rows at N=256,512 with 64 fixed seeds: K=8 (N=256, central steps [4]): S=2.2716+-0.0044, bound=2.7726, observed deficit=0.5010, exact Page deficit=0.4977, residual=+0.0033 (z=+0.75); K=9 (N=512, central steps [4… |
| numeric_deficit_residual_trend | numeric | yes | Finite-size trend across K=4..9: absolute deficit residual decreases along even K 4,6,8: [0.0177, 0.0036, 0.0033] (decreasing=True) and along odd K 5,7,9: [0.0121, 0.0041, 0.0008] (decreasing=True); this extends the T-0… |
| numeric_large_n_turnover | numeric | yes | For N=16..512 (K=4..9) and 64 fixed seeds, every seed turns over at a central step, rises monotonically before and falls monotonically after the peak, and ends at entropy <= 1e-10; maximum Schmidt-bound violation <= 1e-… |
| numeric_large_n_standard_errors | numeric | yes | Mean and standard error over 64 fixed seeds for each N: N=16: 0.9047+-0.0153 (relative SEM 1.69%); N=32: 1.1653+-0.0070 (relative SEM 0.60%); N=64: 1.5850+-0.0072 (relative SEM 0.45%); N=128: 1.8295+-0.0038 (relative SE… |
| numeric_large_n_purity_unitarity | numeric | yes | Across all K=4..9 sizes and 64 seeds with the matrix-free method: max \|\|U^dag U-I\|\| <= 1e-12, max state-norm error <= 1e-12, max \|S_B-S_R\| and max Ritz-trace error <= 1e-10, max purity-identity error <= 1e-10, and… |
| numeric_asymptotic_deterministic_rerun | numeric | yes | A second deterministic run with the same seeds, sizes and control reproduces all mean curves, central entropies and central deficits (max differences <= 1e-12) and the fixed-partition control entropy and purity (max dif… |
| critic_asymptotic_scope | critic | yes | Asymptotic here means only the larger tested dimensions N=256,512 (K=8,9) added to K=4..7. Matrix-free state propagation and full-basis Lanczos reduced-state entropies are used for N=16..512 with 64 fixed seeds, cross-c… |
| critic_lanczos_convergence | critic | yes | Full-basis Lanczos tridiagonalization with two-pass reorthogonalization and a deterministic random start vector is used; the Krylov iteration runs until invariance or dimension reduction (maximum Krylov dimension observ… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `b0083bd8cf453f1270a522ebf49e4cdf45703f7875fb5abd83f5e6afebfe2271`

### C-PAGE-8 - The fixed-partition unitary control preserves purity and unitarity but produces zero radiation entropy

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the fixed-partition unitary control at N=16..512 (d=2, K=4..9) with 64 fixed seeds, each step applies the block-diagonal operator U_k = D_k (x) I to B_{k-1} = B_k (x) E_k, where D_k is a Haar-random diagonal unitary on B_k (independent random phases per basis state), so there is no basis-state mixing across the partition. The radiation entropy is zero at every step and seed (maximum |S_R| <= 1e-12), the maximum cross-partition amplitude is <= 1e-12, radiation purity is one (max |purity-1| <= 1e-12), and the evolution stays unitary and norm-preserving (max ||D^dag D-I|| <= 1e-12, max state-norm error <= 1e-12). The three toy controls are distinct: random-unitary mixing has central mean entropies 2.2716+-0.0044, 2.5244+-0.0019 at N=256,512 with a Page turnover; this fixed-partition unitary control has zero entanglement and purity one; the non-unitary reset control at N=64 has final mean entropy 2.7822+-0.0254, final mean purity 0.0865 and maximum purity error 0.9576, failing purity recovery. A deterministic rerun reproduces the control curves to <= 1e-12. This is a NUMERICALLY_SUPPORTED negative-control result only.

**Assumptions:** Same finite-dimensional toy setup, K=4..9 (N=16..512) and fixed seeds as C-PAGE-7; Step operator U_k = D_k (x) I_{E_k} on B_{k-1} = B_k (x) E_k with D_k a diagonal unitary whose phases are iid uniform on [0, 2*pi), generated from the fixed seed; Initial state is the basis state |0...0> on B_0 with radiation empty; because the step operator has no off-diagonal basis-state elements, the state remains |0...0> up to phases and radiation stays a pure product state; Entropy and purity are computed by the same full-basis Lanczos method from the matrix-free reduced state at every step; Predeclared thresholds: maximum |S_R| <= 1e-12, cross-partition amplitude <= 1e-12, |purity-1| and norm/unitarity errors <= 1e-12; Reset-control contrast uses the published T-013 non-unitary reset simulation at N=64, K=6, d=2 with the same 64 seeds

**Scope:** Deliberately restricted unitary control in the finite-dimensional toy model only. It shows that unitary evolution and purity preservation alone, without state mixing between the retained factor and the emitted qubit, produce no radiation entanglement and no Page curve. It is distinct from the random-unitary model and from the non-unitary reset control, is not a physical evaporation model, does not claim that nature is non-unitary or that the black-hole information paradox is resolved, and makes no quantum-gravity claim. Physical interpretation remains HYPOTHESIS; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_fixed_partition_zero_entropy | numeric | yes | Fixed-partition unitary control at K=4..9 (N=16..512) and 64 fixed seeds: the step operator U_k = D_k (x) I keeps the partition B_k (x) E_k with no cross-partition amplitude and the radiation entropy is zero at every st… |
| numeric_fixed_partition_unitarity_purity | numeric | yes | Fixed-partition control preserves purity and unitarity for all K=4..9 and seeds: max \|purity-1\|, max \|\|D^dag D-I\|\| and max state-norm error are each <= 1e-12. |
| numeric_fixed_partition_contrast | numeric | yes | Three distinct toy signatures at K=8,9: random-unitary mixing has central mean entropies 2.2716+-0.0044, 2.5244+-0.0019 with a Page turnover; the fixed-partition unitary control has max \|S_R\| <= 1e-12 and purity 1 (un… |
| numeric_fixed_partition_standard_errors | numeric | yes | Fixed-partition control over 64 fixed seeds for K=[4, 5, 6, 7, 8, 9]: all standard errors are finite, non-negative and zero to numerical precision (entropy is zero for every seed). |
| numeric_asymptotic_deterministic_rerun | numeric | yes | A second deterministic run with the same seeds, sizes and control reproduces all mean curves, central entropies and central deficits (max differences <= 1e-12) and the fixed-partition control entropy and purity (max dif… |
| critic_fixed_partition_control_scope | critic | yes | The fixed-partition control is deliberately restricted: each step applies a diagonal unitary on the retained factor B_k and the identity on the emitted qubit E_k, with no basis-state mixing. It is exactly unitary and pu… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `3ae3c1ebd959c62bd17d2a9630fca08e26a7395f70d65840f6abdcad1ecfed86`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-7 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-8 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 391
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- N = d^K with d=2 and K=8,9 (N=256,512); Page time k_P = K/2
- S_R(k) = -Tr rho_R ln rho_R; Schmidt spectrum from singular values of psi_k (B_k x R_k)
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2
- Control: fixed-partition or thermal/greybody-inspired toy emission with explicit assumptions
- The random-unitary toy Page deficit remains stable at larger N and alternative emission controls can be distinguished within the toy model.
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

- Runtime: 7.912 s; max RSS: 172818432 KB
- Notes: max RSS 172818432 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Compare random-unitary emission with a toy greybody-suppressed partial-mixing emission control at K=8,9 and compute tripartite information in the toy model, keeping physical interpretation HYPOTHESIS.
- Test subsystem-resolved entropies and mutual information at K=8,9 with matrix-free Lanczos methods and exact dense checks for K<=7.
- Test larger dimensions K=10,11 (N=1024,2048) with matrix-free state updates and truncated or full Krylov entropy methods, without claiming a physical Page curve.

## Resource usage

- Daily cycles: 5/12 (remaining today: 7)
- Runtime today: 13.655 s
- LLM calls/tokens today: 5/1964

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-015
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
