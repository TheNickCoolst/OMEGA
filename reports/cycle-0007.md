# Research Cycle 0007 - T-007: Thermodynamic derivation of the Einstein equations (Jacobson route)

- Date (UTC): 2026-12-18T15:29:17+00:00
- Task: T-007 (priority 7)
- Status: **completed**
- Runtime: 0.341 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=360, fallbacks=0
- Report files: theory theories/T-007-thermodynamic-derivation-of-the-einstein-couplin.md; dashboard data rebuilt separately
- Next task: T-008 - Spectral dimension of 2D causal sets (implementation); prompt: `prompts/generated/T-008-spectral-dimension-of-2d-causal-sets.md`

## Objective

Re-derive the Einstein equations from delta Q = T dS at a local Rindler horizon with Unruh temperature and Bekenstein-Hawking entropy; verify algebraically that the entropy density eta = k_B c^3/(4 G hbar) fixes the Einstein coupling 8 pi G/c^4 and that the result is fixed only up to a cosmological constant term.

## Equations

- delta Q = integral T_ab k^a k^b dlambda dA
- dS = eta delta A, eta = k_B c^3/(4 G hbar)
- T = hbar a / (2 pi c k_B) (Unruh temperature of a local Rindler horizon)
- For all null k: (R_ab - 1/2 R g_ab + Lambda g_ab - 8 pi G/c^4 T_ab) k^a k^b = 0 implies the Einstein equations up to a trace term

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-JAC-1: Horizon thermodynamics fixes the Einstein coupling 8 pi G / c^4 under stated eq… | **FORMALLY_VERIFIED** | Algebraic coefficient matching, Raychaudhuri expansion and SI dimensional analysis in a local thermodynamic a… | `0b2c2016bf06dfb8` |

### C-JAC-1 - Horizon thermodynamics fixes the Einstein coupling 8 pi G / c^4 under stated equilibrium assumptions

**Status:** FORMALLY_VERIFIED

**Statement:** Under the stated local Rindler equilibrium assumptions (theta = sigma = 0 at p, entropy density eta = k_B c^3/(4 G hbar), Unruh temperature T = hbar a/(2 pi c k_B)), delta Q = T dS for all null horizon generators gives R_ab k^a k^b = (8 pi G / c^4) T_ab k^a k^b. Because g_ab k^a k^b = 0, the trace and cosmological-constant terms drop out of this projection; Lambda enters only as an undetermined integration constant.

**Assumptions:** Local Rindler causal horizon through each spacetime point, with boost Killing vector chi^a = -kappa lambda k^a; Local thermodynamic equilibrium at p: expansion theta = 0 and shear sigma_ab = 0; O(lambda^2) terms neglected; Horizon entropy proportional to area with Bekenstein-Hawking density eta = k_B c^3/(4 G hbar); Unruh temperature T_U = hbar a/(2 pi c k_B) for an accelerated observer just inside the horizon; Matter stress tensor T_ab with negligible quantum fluctuations; lambda and kappa cancel from the coefficient

**Scope:** Algebraic coefficient matching, Raychaudhuri expansion and SI dimensional analysis in a local thermodynamic argument. The standard inference from the null-null projection to the full Einstein equations uses the Bianchi identity and stress-energy conservation and is stated, not formalised. The claim that nature realises the equilibrium conditions is the HYPOTHESIS H-009, not part of this verified claim.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_entropy_density_from_area_law | symbolic | yes | d/dA [k_B c^3 A/(4 G hbar)] = k_B c^3/(4 G hbar) = eta: the area law fixes the entropy density |
| symbolic_natural_units_eta_is_quarter | symbolic | yes | with G=c=hbar=k_B=1, eta = 1/4 |
| symbolic_natural_units_unruh_temperature | symbolic | yes | with c=hbar=k_B=1, T_U = kappa/(2 pi) |
| symbolic_null_projection_g_terms_drop | symbolic | yes | (R_ab - 1/2 R g_ab + Lambda g_ab) k^a k^b = R_ab k^a k^b because g_ab k^a k^b = 0; Lambda and the trace term drop out |
| exact_einstein_coupling_8pi | exact | yes | equating the heat and entropy integrands gives R_ab k^a k^b / (T_ab k^a k^b) = 2 pi / eta = 8*pi = 8 pi in natural units; lambda and kappa cancel identically |
| exact_raychaudhuri_leading_expansion | exact | yes | theta = -R_ab k^a k^b lambda + O(lambda^3) satisfies the shear-free Raychaudhuri equation dtheta/dlambda = -theta^2/2 - R_ab k^a k^b with theta(0)=0 through O(lambda^2); hence delta A = -R_ab k^a k^b integral lambda dla… |
| exact_si_dimensional_match | exact | yes | exact dimension algebra: [(G/c^4) T_ab] = L^-2, equal to [R_ab] = L^-2; the SI coefficient is therefore 8 pi G/c^4 |
| critic_equilibrium_assumptions | critic | yes | Assumptions: local Rindler horizon through a point p; boost Killing vector normalized as chi^a = -kappa lambda k^a; local equilibrium theta = sigma = 0 at p; entropy proportional to horizon area with the Bekenstein-Hawk… |
| critic_lambda_and_units | critic | yes | Lambda enters only as an integration constant; its value is not derived. Natural units G=c=hbar=k_B=1 are used for the coefficient 2 pi/eta = 8 pi; the SI factor G/c^4 is fixed uniquely by dimensional analysis. No claim… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `0b2c2016bf06dfb82a94a350c0dcb2107080232dba6244aef5cd5d9b77e8dabd`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-JAC-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 360
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- delta Q = integral T_ab k^a k^b dlambda dA
- dS = eta delta A, eta = k_B c^3/(4 G hbar)
- T = hbar a / (2 pi c k_B) (Unruh temperature of a local Rindler horizon)
- For all null k: (R_ab - 1/2 R g_ab + Lambda g_ab - 8 pi G/c^4 T_ab) k^a k^b = 0 implies the Einstein equations up to a trace term
- Einstein's field equations follow from horizon thermodynamics plus the Bekenstein-Hawking entropy density.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 5
- Issues: none

## Theoretical Physics review

- Claims checked: 1
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.279 s; max RSS: 123916 KB
- Notes: within targets: runtime 0.28s, max RSS 123916 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Implement T-008: spectral dimension of 2D causal sets.
- Test non-equilibrium entropy production terms beyond local equilibrium (new follow-up task; no claim yet).
- Check whether the trace term integration constant can be fixed by additional thermodynamic input (open hypothesis).

## Resource usage

- Daily cycles: 7/12 (remaining today: 5)
- Runtime today: 3.899 s
- LLM calls/tokens today: 7/1953

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-007
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
