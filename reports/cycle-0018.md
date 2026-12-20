# Research Cycle 0018 - T-014: Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation

- Date (UTC): 2026-12-20T22:44:17+00:00
- Task: T-014 (priority 14)
- Status: **completed**
- Runtime: 1.857 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=441, fallbacks=0
- Report files: theory theories/T-014-subsystem-resolved-entropies-and-scrambling-diag.md; dashboard data rebuilt separately
- Next task: T-015 - Asymptotic Page-deficit scaling and alternative emission controls (implementation); prompt: `prompts/generated/T-015-asymptotic-page-deficit-scaling-and-alternative.md`

## Objective

Extend the random-unitary evaporation toy model to subsystem-resolved radiation entropies and scrambling diagnostics (for example mutual information between complementary radiation subsets and subsystem purity) and compare with a product/reset control, while stating clearly that no physical Hawking or quantum-gravity claim is made.

## Equations

- Radiation R_k = E_1 ... E_k; for a subset A of emitted qubits, S_A = -Tr rho_A ln rho_A
- Mutual information I(A:B) = S_A + S_B - S_{AB} for complementary radiation subsets
- Scrambling diagnostic: subsystem purity Tr(rho_A^2) and its deviation from the maximally mixed value

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-5: Subsystem-resolved radiation entropy, mutual information and purity show intern… | **NUMERICALLY_SUPPORTED** | Numerical finite-size statement for the tested random-unitary toy model only (N=64, K=6, d=2, 64 fixed seeds … | `a7baa5b5c92e0ec8` |
| C-PAGE-6: The product/reset control has zero radiation mutual information and separates s… | **NUMERICALLY_SUPPORTED** | Deliberately non-unitary product/reset control in the finite-dimensional toy model only. It shows that intern… | `257e51fc352b917f` |

### C-PAGE-5 - Subsystem-resolved radiation entropy, mutual information and purity show internal scrambling in the unitary toy model

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional random-unitary toy model with N=64=2^6 and 64 fixed seeds, the radiation R_k = E_1...E_k at even steps k=2,4,6 is split into the earliest half A=E_1...E_{k/2} and the latest half B=E_{k/2+1}...E_k. Across seeds: k=2 (emitted fraction 0.33, A=1 qubits, B=1 qubits): I(A:B)=0.0752+-0.0038 (min 0.0186), S_A=0.6703+-0.0025, S_B=0.6684+-0.0021, S_AB=1.2635+-0.0051, purity(A)=0.5225+-0.0024 vs maximally mixed 1/2=0.5000 (min per-seed excess 0.0012), purity(B)=0.5245+-0.0020 vs 1/2=0.5000; k=4 (emitted fraction 0.67, A=2 qubits, B=2 qubits): I(A:B)=1.2731+-0.0084 (min 1.0520), S_A=1.2635+-0.0051, S_B=1.2705+-0.0053, S_AB=1.2609+-0.0057, purity(A)=0.3103+-0.0027 vs maximally mixed 1/4=0.2500 (min per-seed excess 0.0229), purity(B)=0.3074+-0.0028 vs 1/4=0.2500; k=6 (emitted fraction 1.00, A=3 qubits, B=3 qubits): I(A:B)=3.1699+-0.0144 (min 2.9238), S_A=1.5850+-0.0072, S_B=1.5850+-0.0072, S_AB=0.0000+-0.0000, purity(A)=0.2466+-0.0022 vs maximally mixed 1/8=0.1250 (min per-seed excess 0.0894), purity(B)=0.2466+-0.0022 vs 1/8=0.1250. The mean mutual information I(A:B)=S_A+S_B-S_AB is positive for every seed at every step and increases strictly with the emitted fraction (0.0752 < 1.2731 < 3.1699). Every seed has subsystem purity Tr(rho_A^2) above the maximally mixed value 1/dim_A by more than 0.0001 (and likewise for B). Exact dense identities hold: maximum complement-entropy error 6.66e-16, subadditivity violation 0.00e+00, Araki-Lieb violation 0.00e+00, purity identity error 5.55e-16; the dense radiation entropy agrees with simulate_seed; a deterministic rerun matches all means to 0.00e+00. In the K=4,5,6,7 scan (N=16,32,64,128, last even step, balanced halves) the same pattern is stable across N: K=4 (N=16, k=4): I(A:B)=1.8095+-0.0306 (min 0.9586), purity(A)=0.4826 vs maximally mixed 0.2500 (min per-seed excess 0.1073), control |I|max=8.88e-16; K=5 (N=32, k=4): I(A:B)=1.6616+-0.0141 (min 1.3003), purity(A)=0.3602 vs maximally mixed 0.2500 (min per-seed excess 0.0628), control |I|max=1.33e-15; K=6 (N=64, k=6): I(A:B)=3.1699+-0.0144 (min 2.9238), purity(A)=0.2466 vs maximally mixed 0.1250 (min per-seed excess 0.0894), control |I|max=1.33e-15; K=7 (N=128, k=6): I(A:B)=2.9788+-0.0082 (min 2.8305), purity(A)=0.1879 vs maximally mixed 0.1250 (min per-seed excess 0.0432), control |I|max=1.33e-15. This is a NUMERICALLY_SUPPORTED finite-size toy-model result only.

**Assumptions:** Finite-dimensional random-unitary toy model: N=d^K with d=2, K=6 (N=64) and scan K=4,5,6,7 (N=16,32,64,128); B_0 starts pure |0...0>, radiation starts empty; At step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2, an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins the radiation, and B_k is traced out; Fixed seeds are 20261220..20261283 (64 seeds); mean and standard error use sample standard deviation with ddof=1; Balanced radiation split at even k: A = earliest k/2 emitted qubits, B = latest k/2 emitted qubits; for the K=4,5,6,7 scan the last even step k<=K is used (k=K if K even, else K-1); Entropies are von Neumann entropies in nats from exact dense reduced density matrices (partial trace over the black-hole factor and the complementary radiation qubits); purity is Tr(rho_A^2); Predeclared thresholds: I(A:B) per seed > 0.001 at k=2 and > 0.5 at k>=4 (scan > 0.5); purity excess per seed > 0.0001; relative SEM <= 10%; identity error <= 1e-10

**Scope:** Numerical finite-size statement for the tested random-unitary toy model only (N=64, K=6, d=2, 64 fixed seeds for k=2,4,6 and K=4,5,6,7 at the last even step). Entropies and purities are model quantities. No asymptotic scaling exponent, no physical Hawking radiation, black-hole geometry, quantum-gravity or information-paradox claim is made. Physical interpretation remains HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_subsystem_mutual_information | numeric | yes | Unitary random-unitary model at N=64, K=6, d=2 with 64 fixed seeds and balanced radiation splits A=earliest half, B=latest half: k=2 (emitted fraction 0.33, A=1 qubits, B=1 qubits): S_A=0.6703+-0.0025, S_B=0.6684+-0.002… |
| numeric_subsystem_purity | numeric | yes | Subsystem purity Tr(rho_A^2) exceeds the maximally mixed value 1/dim_A for every seed at every step (margin > 0.0001): k=2: mean purity(A)=0.5225+-0.0024 vs 1/2=0.5000 (min per-seed excess 0.0012), mean purity(B)=0.5245… |
| numeric_subsystem_identities | numeric | yes | Exact identities checked with dense reduced density matrices: maximum \|S_A - S_complement(A)\| and \|S_B - S_complement(B)\| = 6.66e-16 (threshold 1e-10); maximum subadditivity violation of I(A:B) = 0.00e+00; maximum A… |
| numeric_subsystem_deterministic_rerun | numeric | yes | A second deterministic run with the same 64 seeds reproduces all subsystem mean values (I(A:B), S_A, S_B, S_AB, purity(A), purity(B)) and control means to maximum difference 0.00e+00 (threshold 1e-12). |
| critic_subsystem_scope | critic | yes | Subsystem diagnostics are computed only in the finite-dimensional random-unitary toy model (N=64, K=6, d=2, 64 fixed seeds, balanced earliest/latest radiation splits at even steps k=2,4,6, plus the last even step for K=… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `a7baa5b5c92e0ec89ca4ddf8ca61dccc1a6621e6ebf2910eff79be278dbf658d`

### C-PAGE-6 - The product/reset control has zero radiation mutual information and separates scrambling from product emission

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the product/reset control at the same N=64, K=6, d=2 and 64 fixed seeds, the remaining black hole is reset to pure |0...0> after each emission so the radiation density matrix factorizes: across all seeds and steps k=2,4,6 the maximum |I(A:B)| is 1.33e-15, the maximum purity-factorization error is 2.22e-16, and the maximum entropy-additivity error is 1.05e-15; the dense control entropy matches simulate_reset_control. In the K=4,5,6,7 scan the maximum control |I(A:B)| is 1.33e-15. The contrast with the unitary model is: k=2: unitary 0.0752+-0.0038 vs control 4.86e-17; k=4: unitary 1.2731+-0.0084 vs control -4.16e-17; k=6: unitary 3.1699+-0.0144 vs control 4.86e-16 (mean contrast threshold > 0.5 after the Page time and per-seed I > 0.001 at k=2). Every seed in the K=4..7 scan has I(A:B) > 0.5 and purity above the maximally mixed value while the control has |I| <= 1e-12. This is a NUMERICALLY_SUPPORTED negative-control result only.

**Assumptions:** Same Haar-unitary sequence and fixed seeds as the T-014 unitary model; after each emission B_k is reset to pure |0...0> (explicitly non-unitary); The reset destroys correlations between the remaining black hole and radiation, so rho_R(k) is the tensor product of the single-emission states rho_E1 (x) ... (x) rho_Ek and for any partition A,B the mutual information is identically zero; Control subsystem density matrices are built explicitly by Kronecker products of the 2x2 single-emission states; entropies and purities are dense; Predeclared thresholds: control |I(A:B)| <= 1e-12, purity-factorization and entropy-additivity error <= 1e-12, mean contrast > 0.5 after the Page time

**Scope:** Deliberately non-unitary product/reset control in the finite-dimensional toy model only. It shows that internal radiation mutual information and subsystem-purity excess present in the unitary toy model are absent when radiation is emitted as a product state. It is not a physical evaporation model, does not claim that nature is non-unitary, and does not resolve or support any claim about the black-hole information paradox; physical interpretation remains HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_control_zero_mutual_information | numeric | yes | Product/reset control at the same seeds and steps: maximum \|I(A:B)\| across all seeds and steps is 1.33e-15 (threshold 1e-12) and 1.33e-15 in the K=4..7 scan; maximum purity-factorization error 2.22e-16; maximum entrop… |
| numeric_control_scrambling_contrast | numeric | yes | Unitary vs product/reset control: mean I(A:B) at k=2,4,6 is 0.0752+-0.0038 vs control 4.86e-17, 1.2731+-0.0084 vs control -4.16e-17, 3.1699+-0.0144 vs control 4.86e-16 (contrast threshold > 0.5 after the Page time and p… |
| numeric_subsystem_standard_errors | numeric | yes | All standard errors over 64 fixed seeds are finite and non-negative for unit and control entropies, mutual information and purities at all steps and scan sizes; relative SEM of I(A:B) is below the 10% threshold at all s… |
| numeric_subsystem_identities | numeric | yes | Exact identities checked with dense reduced density matrices: maximum \|S_A - S_complement(A)\| and \|S_B - S_complement(B)\| = 6.66e-16 (threshold 1e-10); maximum subadditivity violation of I(A:B) = 0.00e+00; maximum A… |
| critic_control_scope | critic | yes | The product/reset control is deliberately non-unitary: after each emission the remaining black hole is reset to a pure state, so the radiation density matrix factorizes into single-emission states and I(A:B) is identica… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `257e51fc352b917f9dc4ec848e961b44e871ed6aaa2ee77e326818cb38167cdc`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-5 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-6 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 441
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Radiation R_k = E_1 ... E_k; for a subset A of emitted qubits, S_A = -Tr rho_A ln rho_A
- Mutual information I(A:B) = S_A + S_B - S_{AB} for complementary radiation subsets
- Scrambling diagnostic: subsystem purity Tr(rho_A^2) and its deviation from the maximally mixed value
- Random-unitary evaporation produces subsystem-resolved scrambling and mutual-information patterns in the toy model that are absent in a product or reset control.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 3
- Verification methods: 4
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 1.830 s; max RSS: 140296192 KB
- Notes: max RSS 140296192 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Test asymptotic scaling of the Page deficit for N=256,512 with matrix-free or Lanczos methods and alternative controls.
- Compare random-unitary emission with a thermal or greybody-inspired emission model as a toy, keeping physical interpretation HYPOTHESIS.
- Study tripartite information and entanglement structure across black hole and complementary radiation subsets in the toy model, with exact dense checks.

## Resource usage

- Daily cycles: 4/12 (remaining today: 8)
- Runtime today: 5.697 s
- LLM calls/tokens today: 4/1573

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-014
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
