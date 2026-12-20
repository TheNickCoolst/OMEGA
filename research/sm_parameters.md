# Dimensionless parameters of the Standard Model: inventory and structural origin (T-011)

- Task: T-011 (priority 11)
- Data file: [`datasets/sm_parameters.json`](../datasets/sm_parameters.json)
- Implementation: [`physics/sm_parameters.py`](../physics/sm_parameters.py)
- Experiment runner: [`experiments/exp_sm_parameters.py`](../experiments/exp_sm_parameters.py)
- Sources checked and retrieved: **2026-12-20** (UTC)

This document is a sourced inventory, not a derivation from first principles.
Every numerical value below is a published CODATA 2022 or PDG 2026 input (or a
derived ratio whose formula and inputs are stated). No parameter value is
derived in this repository. Candidate deeper origins are recorded only as
**HYPOTHESIS** entries H-013..H-016.

## 1. Sources checked

| ID | Citation | Exact location | URL | Retrieved |
| --- | --- | --- | --- | --- |
| `CODATA2022-ALPHA` | P. J. Mohr, D. B. Newell, B. N. Taylor and E. Tiesinga, CODATA recommended values of the fundamental physical constants: 2022, Rev. Mod. Phys. 97, 025002 (2025) | NIST CODATA value page: fine-structure constant | <https://physics.nist.gov/cgi-bin/cuu/Value?alph> | 2026-12-20 |
| `CODATA2022-MASS-RATIOS` | P. J. Mohr et al., CODATA 2022, NIST SP 961 (2024); Fundamental Physical Constants - Extensive Listing | Extensive Listing, rows electron-muon, electron-tau and electron-proton mass ratio | <https://physics.nist.gov/cuu/pdf/all.pdf> | 2026-12-20 |
| `PDG2026-PHYS` | F. Takahashi et al. (Particle Data Group), Review of Particle Physics, Int. J. Mod. Phys. A 41, 2630011 (2026) | 1. Physical Constants, Table 1.1 (revised May 2026), p. 1 | <https://pdg.lbl.gov/2026/reviews/rpp2026-rev-phys-constants.pdf> | 2026-12-20 |
| `PDG2026-CKM` | F. Takahashi et al. (Particle Data Group), Review of Particle Physics 2026 | 12. CKM Quark-Mixing Matrix, Sec. 12.4, Eqs. (12.26)-(12.28) | <https://pdg.lbl.gov/2026/reviews/rpp2026-rev-ckm-matrix.pdf> | 2026-12-20 |
| `PDG2026-NEUTRINO` | F. Takahashi et al. (Particle Data Group), Review of Particle Physics 2026 | 14. Neutrino Masses, Mixing, and Oscillations, Table 14.7, column Ref. [193] w SK-ATM & IC24, normal ordering (NO) | <https://pdg.lbl.gov/2026/reviews/rpp2026-rev-neutrino-mixing.pdf> | 2026-12-20 |
| `PDG2026-QCD` | F. Takahashi et al. (Particle Data Group), Review of Particle Physics 2026 | 9. Quantum Chromodynamics, Sec. 9.1 opening paragraph | <https://pdg.lbl.gov/2026/reviews/rpp2026-rev-qcd.pdf> | 2026-12-20 |
| `PDG2026-ASTRO` | F. Takahashi et al. (Particle Data Group), Review of Particle Physics 2026 | 2. Astrophysical Constants and Parameters, Table 2.1, rows `Omega_Lambda` and `Lambda` | <https://pdg.lbl.gov/2026/reviews/rpp2026-rev-astrophysical-constants.pdf> | 2026-12-20 |

Checked excerpts recorded in the dataset:

- CODATA 2022: `alpha = 7.297 352 5643(11) x 10^-3`; `m_e/m_p = 5.446 170 214 889(94) x 10^-4`; `m_e/m_mu = 4.836 331 70(11) x 10^-3`; `m_e/m_tau = 2.875 85(19) x 10^-4`.
- PDG 2026 Table 1.1: `m_p/m_e = 1836.152 673 426(32)`; `sin^2 hat(theta)(M_Z)(MS) = 0.231 22(6)`; `alpha_s(m_Z) = 0.1180(9)`; `G_N = 6.674 30(15) x 10^-11 m^3 kg^-1 s^-2`.
- PDG 2026 CKM Eqs. (12.26)-(12.28): `lambda = 0.22517 +- 0.00068`; `A = 0.826 +0.017/-0.015`; `rhobar = 0.1576 +0.0092/-0.0091`; `etabar = 0.3556 +0.0071/-0.0069`; `sin theta_12 = 0.22517 +- 0.00068`; `sin theta_13 = 0.003763 +0.000088/-0.000083`; `sin theta_23 = 0.04189 +0.00081/-0.00069`; `delta = 1.154 +- 0.025`.
- PDG 2026 Table 14.7 (NO, column with SK-ATM & IC24): `sin^2 theta_12 = 3.08 +0.12/-0.11 x 10^-1`; `sin^2 theta_23 = 4.70 +0.17/-0.13 x 10^-1`; `sin^2 theta_13 = 2.215 +0.056/-0.058 x 10^-2`; `delta_CP = 212 +26/-41` degrees.
- PDG 2026 QCD Sec. 9.1: EDM limits constrain `|theta_QCD| <~ 10^-10`.
- PDG 2026 Table 2.1: `Omega_Lambda = 0.685(7)`; `Lambda = 1.088(30) x 10^-56 cm^-2`.

## 2. Inventory

All entries are dimensionless. Angle phases are stored in radians; the PDG
Table 14.7 degree values for `delta_CP` are converted by the exact factor
`pi/180`.

| ID | Class | Value | Scheme / scale | Source / exact locator |
| --- | --- | --- | --- | --- |
| `alpha_em` | gauge coupling | `7.2973525643e-3 +- 1.1e-12` (= `1/137.035999177(21)`) | `Q^2 = 0` (Thomson limit) | `CODATA2022-ALPHA`, NIST page for alpha; also PDG 2026 Table 1.1 |
| `alpha_s_MZ` | gauge coupling | `0.1180 +- 0.0009` | MS-bar, `n_f = 5`, scale `M_Z` | `PDG2026-PHYS`, Table 1.1 row `alpha_s(m_Z)` |
| `sin2_theta_W_MS_MZ` | gauge coupling | `0.23122 +- 0.00006` | MS-bar effective angle, scale `M_Z` | `PDG2026-PHYS`, Table 1.1 row `sin^2 hat(theta)(M_Z)(MS)` |
| `m_e_over_m_p` | mass ratio | `5.446170214889e-4 +- 9.4e-15` (inverse `1836.152673426(32)`) | low energy | `CODATA2022-MASS-RATIOS`, Extensive Listing; inverse from PDG 2026 Table 1.1 |
| `m_e_over_m_mu` | mass ratio | `4.83633170e-3 +- 1.1e-10` | low energy | `CODATA2022-MASS-RATIOS`, Extensive Listing |
| `m_e_over_m_tau` | mass ratio | `2.87585e-4 +- 1.9e-8` | low energy | `CODATA2022-MASS-RATIOS`, Extensive Listing |
| `ckm_sin_theta12` | mixing angle | `0.22517 +- 0.00068` | standard CKM parameterization, unitarity-constrained global fit | `PDG2026-CKM`, Eq. (12.28); Wolfenstein `lambda` in Eq. (12.26) |
| `ckm_sin_theta13` | mixing angle | `0.003763 +0.000088/-0.000083` | same | `PDG2026-CKM`, Eq. (12.28) |
| `ckm_sin_theta23` | mixing angle | `0.04189 +0.00081/-0.00069` | same | `PDG2026-CKM`, Eq. (12.28) |
| `ckm_delta_cp` | CP phase | `1.154 +- 0.025` rad | same | `PDG2026-CKM`, Eq. (12.28) |
| `pmns_sin2_theta12` | mixing angle | `0.308 +0.012/-0.011` | 3-neutrino mixing, normal ordering | `PDG2026-NEUTRINO`, Table 14.7 column Ref. [193] w SK-ATM & IC24 (NO) |
| `pmns_sin2_theta23` | mixing angle | `0.470 +0.017/-0.013` | same | same |
| `pmns_sin2_theta13` | mixing angle | `0.02215 +0.00056/-0.00058` | same | same |
| `pmns_delta_cp` | CP phase | `212 +26/-41` deg = `3.7000980142279785 +0.4537856055185257/-0.7155849933176751` rad | same | same |
| `theta_qcd` | CP phase bound | `\|theta_QCD\| <~ 1e-10` (order-of-magnitude bound, no central value) | CP-violating theta term, EDM limits | `PDG2026-QCD`, Sec. 9.1 opening paragraph |
| `omega_lambda` | cosmological term | `0.685 +- 0.007` | flat 6-parameter LambdaCDM fit, Planck 2018 TT+TE+EE+lowE+lensing | `PDG2026-ASTRO`, Table 2.1 row `Omega_Lambda` |
| `lambda_planck_units` (derived) | cosmological term | `2.842160970724661e-122 +- 7.836843515063354e-124` | derived `Lambda * (h/(2*pi)) * G / c^3` | PDG 2026 Table 2.1 (`Lambda = 1.088(30)e-56 cm^-2`) and Table 1.1 (`G, h, c`) |
| `rho_lambda_over_rho_planck` (derived) | cosmological term | `1.1308599188842235e-123 +- 3.118180959149993e-125` | derived `Lambda * (h/(2*pi)) * G / (8*pi*c^3) = (Lambda l_P^2)/(8*pi)` | same |

The derived entries are computed at 60 decimal digits from the rounded PDG
values. The relative standard uncertainty is dominated by the 2.8% uncertainty
of the tabulated `Lambda`; the `G` contribution is 2.2e-5.

### What is deliberately not listed as a direct entry

- Quark Yukawa couplings at a fixed renormalization scheme and scale (the
  CKM angles and charged-fermion mass ratios encode part of the flavor
  structure, but the full Yukawa matrices are scale dependent).
- The Higgs quartic coupling and absolute Higgs vacuum expectation value
  (the latter is dimensionful).
- Absolute neutrino masses (dimensionful), the neutrino mass ordering and
  the two Majorana phases (not measured).
- The electromagnetic coupling at `M_Z` or other running values (the inventory
  quotes `alpha` at `Q^2 = 0` and `alpha_s`, `sin^2 theta_W` at `M_Z`).
- The gravitational coupling itself is dimensionful; the cosmological-term
  entries above are dimensionless ratios.

This is a representative sourced inventory for the classes named in T-011, not
a proof that the Standard Model has only these parameters.

## 3. Dimensional analysis: why none follows from `G, hbar, c`

The 3x3 dimension matrix of `(G, hbar, c)` in `(M, L, T)` row order is

```text
[ -1  1  0 ]
[  3  2  1 ]
[ -2 -1 -1 ]
```

with determinant `2`. The null space is trivial: `G^a hbar^b c^d` is
dimensionless iff `a = b = d = 0`, so the only dimensionless monomial is the
constant `1`.

All 15 measured direct entries have published uncertainty intervals excluding
`1`; the closest measured interval is `pmns_delta_cp`, at a conservative
distance of about `3.77 sigma` from `1` rad. `theta_QCD` obeys
`|theta| <~ 1e-10 < 1`. Hence none of the listed parameters can be fixed by
dimensional analysis using `G, hbar, c` alone.

This extends the T-002 result (H-002 **REFUTED** for `alpha` as a monomial in
`G, hbar, c`) to the listed inventory. It is a no-go only for monomial
dimensional analysis; it does not exclude a deeper theory with new
dimensionless structure, and it does not derive any number.

## 4. Candidate structural origins (HYPOTHESIS only)

The following table lists candidate deeper origins. None is derived,
calculated or tested here; each is recorded as **HYPOTHESIS** in
[`hypotheses/registry.json`](../hypotheses/registry.json) with `claim_id: null`.

| Class | Candidate deeper origins (speculative) | Hypothesis |
| --- | --- | --- |
| Gauge couplings (`alpha`, `alpha_s`, `sin^2 theta_W`) | UV fixed points of a renormalization-group flow; unification boundary conditions; compactification moduli; discrete symmetries relating couplings | H-013 |
| Charged-fermion mass ratios, CKM and PMNS parameters | Compactification moduli; flavor symmetries; landscape statistics / vacuum selection, possibly with anthropic selection | H-014 |
| `theta_QCD` | Peccei-Quinn symmetry (axion) or another UV/CP-conserving boundary condition | H-015 |
| Cosmological term (`Omega_Lambda`, `Lambda l_P^2`, `rho_Lambda/rho_Pl`) | Landscape statistics with anthropic selection; dynamical relaxation or sequestering | H-016 |

These are candidate structural origins only. No working model is constructed,
no parameter is fitted, and none of these statements is evidence for a specific
deeper theory.

## 5. Verification and critic audit

Deterministic checks in `physics/sm_parameters.py` and the T-011 cycle:

- **Metadata/provenance:** all 16 direct entries and 2 derived entries have an
  allowed HTTPS NIST/PDG source URL, retrieval date `2026-12-20`, exact
  table/section locator, class and dimensionless unit (`1` or `rad`). Derived
  entries state their formula and source inputs.
- **Dimensional no-go:** exact determinant and null space check plus symbolic
  verification plus interval check that all direct entries exclude 1.
- **Internal consistency (numeric):** CKM and PMNS central value sets define
  unitary 3x3 matrices (residuals below `1e-12`); `alpha * alpha^-1 = 1`
  within `5e-12`; `(m_e/m_p)^-1` matches the published `m_p/m_e` within
  `2e-13` relative; the two derived cosmological ratios recompute from stored
  PDG/CODATA inputs to better than `1e-12` relative and obey the explicit
  `8*pi` relation.
- **Critic audit:** no fabricated values or uncertainty; `theta_QCD` is kept as
  a bound; scheme/scale/ordering/model dependence is stated; the inventory is
  not called a first-principles derivation; candidate origins stay HYPOTHESIS.

Cycle 15 results: `C-SM-1 = FORMALLY_VERIFIED` (dimensional no-go plus sourced
intervals), `C-SM-2 = NUMERICALLY_SUPPORTED` (provenance and internal
consistency); see [`reports/cycle-0015.md`](../reports/cycle-0015.md).
A passed check is not a physical theory and not a derivation of any constant.

## 6. Reproduce

```bash
python -m pytest -q tests/test_sm_parameters.py
python scripts/run_cycle.py --task-id T-011 --llm-mode deterministic
python scripts/verify_all.py
```
