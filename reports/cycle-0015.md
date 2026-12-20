# Research Cycle 0015 - T-011: Dimensionless parameters of the Standard Model: inventory and structural origin

- Date (UTC): 2026-12-20T11:17:27+00:00
- Task: T-011 (priority 11)
- Status: **completed**
- Runtime: 0.224 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=371, fallbacks=0
- Report files: theory theories/T-011-dimensionless-parameters-of-the-standard-model-i.md; dashboard data rebuilt separately
- Next task: T-012 - Toy Page curve from random-unitary black-hole evaporation (implementation); prompt: `prompts/generated/T-012-toy-page-curve-from-random-unitary-black-hole-ev.md`

## Objective

Build a sourced inventory of dimensionless parameters of the Standard Model and GR, verify that none follows from G, hbar, c dimensional analysis, and map which kinds of new structure could generate each parameter.

## Equations

- alpha = e^2/(4 pi eps_0 hbar c) = 7.2973525643(11)e-3
- m_e/m_p = 1/1836.152673426(32)
- alpha_s(M_Z), sin^2 theta_W, CKM/PMNS mixing angles and phases, theta_QCD, Lambda/(some scale)^4

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-SM-1: Listed Standard Model and cosmological dimensionless parameters cannot be fixed… | **FORMALLY_VERIFIED** | Exact no-go for dimensionless monomials in G, hbar, c, combined with sourced intervals showing that the liste… | `59865e86fa0d4f0a` |
| C-SM-2: Sourced dimensionless-parameter inventory is traceable and internally consistent | **NUMERICALLY_SUPPORTED** | Data provenance, source metadata and arithmetic consistency of the published inventory only. The check does n… | `b70d4deca501914d` |

### C-SM-1 - Listed Standard Model and cosmological dimensionless parameters cannot be fixed by G, hbar and c dimensional analysis

**Status:** FORMALLY_VERIFIED

**Statement:** The dimension matrix of (G, hbar, c) in (M,L,T) row order has determinant 2 and trivial null space, so the only dimensionless monomial G^a hbar^b c^d is 1. For all 15 measured direct entries in datasets/sm_parameters.json the published uncertainty interval excludes 1, and the QCD vacuum angle obeys the published bound |theta_QCD| <~ 1e-10 < 1. The closest measured interval to 1 is pmns_delta_cp at a conservative 3.77 sigma from 1 (interval [2.98451, 4.15388] rad). Hence none of the listed dimensionless parameters follows from G, hbar, c dimensional analysis alone; the T-002 no-go (H-002 REFUTED) remains in force for this extended inventory.

**Assumptions:** Classical dimensional analysis with independent base dimensions M, L, T; Only G, hbar and c are admitted to construct dimensionless monomials; rational exponents; Published CODATA 2022 and PDG 2026 central values and standard uncertainties as stored in datasets/sm_parameters.json; theta_QCD is treated as an order-of-magnitude upper bound |theta| <~ 1e-10 from EDM limits, not as a measured central value

**Scope:** Exact no-go for dimensionless monomials in G, hbar, c, combined with sourced intervals showing that the listed parameters are not 1. The empirical intervals are published inputs, not derived here. The result does not exclude deeper theories with new fields, charges, moduli, fixed points or landscape/anthropic selection, and it does not derive any parameter value.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| exact_dimension_matrix_det | exact | yes | Dimension matrix of (G, hbar, c) in (M,L,T) row order has determinant 2; null-space dimension 0. The only dimensionless monomial G^a hbar^b c^d is 1 (a = b = d = 0). |
| symbolic_dimension_matrix_residual | symbolic | yes | SymPy: det(M) - 2 = 0 and linsolve(M, 0) gives only the trivial exponent vector (0,0,0). |
| interval_all_direct_entries_exclude_one | interval | yes | All 15 measured direct entries have uncertainty intervals excluding 1; theta_QCD has the upper bound \|theta\| <~ 1e-10 < 1. Closest measured interval to 1: pmns_delta_cp at conservative distance 3.77 sigma (interval [2… |
| critic_monomial_scope | critic | yes | Scope: the no-go covers dimensionless monomials in G, hbar and c under classical M,L,T dimensional analysis. It does not exclude a deeper theory with new fields, charges, boundary conditions, moduli, fixed points or sel… |
| critic_source_verification_audit | critic | yes | Source audit on 2026-12-20: CODATA 2022 (NIST alpha page and Extensive Listing PDF) and PDG 2026 reviews were checked directly. Table locations: Physical Constants Table 1.1; CKM review Eqs. (12.26)-(12.28); Neutrino re… |
| critic_inventory_not_first_principles | critic | yes | The inventory is sourced empirical input plus internal consistency checks. No parameter is derived from G, hbar, c or from a deeper theory. Candidate origins are recorded only as HYPOTHESIS entries H-013..H-016. H-002 r… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `59865e86fa0d4f0ad2eed6c2f3d8e837efce61511df5fa9208434b3c2ef09442`

### C-SM-2 - Sourced dimensionless-parameter inventory is traceable and internally consistent

**Status:** NUMERICALLY_SUPPORTED

**Statement:** The inventory records 16 direct entries (15 measured values and 1 bound), 2 derived entries and 7 official NIST/PDG sources with retrieval date 2026-12-20, exact table/section locators and allowed dimensionless units. Its central CKM and PMNS parameter sets form unitary 3x3 mixing matrices with maximum unitarity residual 2.22e-16. The published inverse pairs agree: |alpha * alpha^-1 - 1| = 4.31e-12 and the relative deviation of (m_e/m_p)^-1 from m_p/m_e is 1.49e-13. Recomputation from the stored PDG/CODATA inputs gives Lambda l_P^2 = 2.8421609707246609233e-122 and rho_Lambda/rho_Pl = 1.1308599188842235367e-123, matching the stored values to 3.24e-17 relative. This is provenance and arithmetic consistency only; no parameter is derived from first principles.

**Assumptions:** Published values are taken from CODATA 2022 and PDG 2026 (Table 1.1; CKM Eqs. 12.26-12.28; Neutrino Table 14.7 column Ref. [193] w SK-ATM & IC24, NO; QCD Sec. 9.1; Astrophysical Table 2.1); CKM and PMNS central values are interpreted in the standard 3x3 unitary parameterization with three angles and one Dirac phase; PMNS values assume three-neutrino mixing with normal ordering; theta_QCD is a bound, not a central value; Derived cosmological ratios use rounded PDG Lambda and G, h, c with first-order uncertainty propagation; h and c are exact

**Scope:** Data provenance, source metadata and arithmetic consistency of the published inventory only. The check does not re-measure any quantity and does not derive any parameter or origin. Scheme/scale dependence, model dependence and omitted sectors (Yukawa couplings, Higgs quartic, absolute neutrino masses, Majorana phases) are stated explicitly.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_inventory_counts | numeric | yes | Dataset has 16 direct entries (15 measured + 1 bound), 2 derived entries and 7 sources; class counts {'gauge_coupling': 3, 'mass_ratio': 3, 'mixing_angle': 6, 'cp_phase': 3, 'cosmological_term': 3}. |
| numeric_source_metadata_complete | numeric | yes | All 16 direct and 2 derived entries have a source URL, retrieval date 2026-12-20, exact locator, class and dimensionless unit; 7 sources are official NIST CODATA 2022 or PDG 2026 documents. |
| numeric_ckm_pmns_unitarity | numeric | yes | Central CKM and PMNS parameter sets define unitary 3x3 matrices: max \|V^dag V - I\| = 2.22e-16 (CKM), 1.11e-16 (PMNS); \|det V\| = 1.000000000000, \|det U\| = 1.000000000000. |
| numeric_inverse_relations | numeric | yes | Published inverse pairs agree within rounding: \|alpha * alpha^-1 - 1\| = 4.31e-12; relative deviation of (m_e/m_p)^-1 from m_p/m_e = 1.49e-13. |
| numeric_derived_cosmological_ratios | numeric | yes | 60-digit recomputation from stored PDG/CODATA inputs: Lambda l_P^2 = 2.8421609707246609233e-122 and rho_Lambda/rho_Pl = 1.1308599188842235367e-123; stored-value relative errors 2.70e-17 and 3.24e-17, uncertainty relativ… |
| numeric_theta_qcd_bound_recorded | numeric | yes | theta_QCD is stored as an order-of-magnitude upper bound \|theta\| <~ 1e-10 with no central value; no measurement precision is invented. |
| critic_source_verification_audit | critic | yes | Source audit on 2026-12-20: CODATA 2022 (NIST alpha page and Extensive Listing PDF) and PDG 2026 reviews were checked directly. Table locations: Physical Constants Table 1.1; CKM review Eqs. (12.26)-(12.28); Neutrino re… |
| critic_scheme_scale_and_model_scope | critic | yes | alpha_s(M_Z) and sin^2 hat(theta)(M_Z) are MS-bar, scale-dependent quantities at M_Z; CKM parameters come from a unitarity-constrained global fit; PMNS parameters assume three-neutrino mixing with normal ordering and de… |
| critic_inventory_not_first_principles | critic | yes | The inventory is sourced empirical input plus internal consistency checks. No parameter is derived from G, hbar, c or from a deeper theory. Candidate origins are recorded only as HYPOTHESIS entries H-013..H-016. H-002 r… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `b70d4deca501914d78b63ec89b962a158ab28d38c738553b4353c24b0701180b`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-SM-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-SM-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 371
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- alpha = e^2/(4 pi eps_0 hbar c) = 7.2973525643(11)e-3
- m_e/m_p = 1/1836.152673426(32)
- alpha_s(M_Z), sin^2 theta_W, CKM/PMNS mixing angles and phases, theta_QCD, Lambda/(some scale)^4
- Dimensionless constants require new dimensionless structure beyond G, hbar and c.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 3
- Verification methods: 3
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.151 s; max RSS: 137308 KB
- Notes: within targets: runtime 0.15s, max RSS 137308 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Construct and test a concrete renormalization-group fixed-point or unification model for gauge couplings as a separate task.
- Test a concrete flavor-symmetry or moduli model against CKM/PMNS data with explicit assumptions.
- Compare landscape/anthropic measures for the cosmological constant with explicit priors; no derivation claim.
- Extend the dimensionless inventory to scale-dependent Yukawa couplings, the Higgs quartic coupling and neutrino mass parameters with scheme/scale metadata.

## Resource usage

- Daily cycles: 1/12 (remaining today: 11)
- Runtime today: 0.224 s
- LLM calls/tokens today: 1/371

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-011
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
