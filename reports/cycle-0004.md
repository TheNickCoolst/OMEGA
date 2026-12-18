# Research Cycle 0004 - T-004: Effective loop quantum cosmology bounce

- Date (UTC): 2026-12-18T15:14:17+00:00
- Task: T-004 (priority 4)
- Status: **completed**
- Runtime: 0.377 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=299, fallbacks=0
- Report files: theory theories/T-004-effective-lqc-bounce.md; dashboard data rebuilt separately
- Next task: T-005 - Spectral dimension of discrete toy geometries (executable); prompt: `prompts/generated/T-005-spectral-dimension-of-discrete-toy-geometries.md`

## Objective

Verify symbolically and numerically that the effective flat-FLRW LQC Friedmann equation with dust replaces the big-bang singularity by a bounce at rho_c and reduces to GR at low density.

## Equations

- H^2 = (8 pi G/(3 c^2)) rho (1 - rho/rho_c)
- rho_c = sqrt(3) c^7 / (32 pi^2 gamma^3 hbar G^2) (SI energy density)
- Planck units: rho_c = sqrt(3)/(32 pi^2 gamma^3), a''/a = (4 pi/3) rho (4 rho/rho_c - 1)
- x(tau) = (1 + 9 tau^2/4)^(1/3), x = a/a_min

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-LQC-1: The effective LQC Friedmann equation for dust has a bounce at rho = rho_c with … | **FORMALLY_VERIFIED** | Theorem about the effective minisuperspace model, not full loop quantum gravity. | `2446ca1bb7e07b97` |
| C-LQC-2: The effective dust bounce solution is non-singular, symmetric, matches the anal… | **NUMERICALLY_SUPPORTED** | Numerical support for the effective model's dust bounce; no claim about full quantum gravity. | `5a6206940f2b3fda` |

### C-LQC-1 - The effective LQC Friedmann equation for dust has a bounce at rho = rho_c with H = 0 and positive acceleration, and reduces to GR at low density

**Status:** FORMALLY_VERIFIED

**Statement:** In Planck units (G=c=hbar=1), H^2 = (8 pi/3) rho (1 - rho/rho_c) with rho_c = sqrt(3)/(32 pi^2 gamma^3). For dust, a''/a = (4 pi/3) rho (4 rho/rho_c - 1). At rho = rho_c: H = 0 and a''/a = 4 pi rho_c > 0. For rho_c -> infinity: H^2 -> (8 pi/3) rho and a''/a -> -(4 pi/3) rho. In SI, rho_c = sqrt(3) c^7/(32 pi^2 gamma^3 hbar G^2).

**Assumptions:** Flat FLRW metric; Effective holonomy-corrected LQC dynamics (no inverse-volume or higher-curvature corrections); Dust equation of state p = 0; gamma > 0; gamma = 0.2375 used only as an illustrative value

**Scope:** Theorem about the effective minisuperspace model, not full loop quantum gravity.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_friedmann_at_bounce | symbolic | yes | H^2(rho=rho_c) = 0 exactly in the effective Friedmann equation |
| exact_raychaudhuri | exact | yes | a*a''/a computed from H^2(a) with dust continuity equals (4 pi/3) rho (4 rho/rho_c - 1) |
| symbolic_bounce_acceleration | symbolic | yes | at rho=rho_c: a''/a = 4 pi rho_c > 0, so the bounce is a minimum of the scale factor |
| symbolic_gr_raychaudhuri_limit | symbolic | yes | for rho_c -> infinity: a''/a -> -(4 pi/3) rho (GR dust deceleration) |
| symbolic_acceleration_sign_change | symbolic | yes | a''/a = (4 pi/3) rho (4 rho/rho_c - 1): deceleration in GR limit, acceleration near the bounce, zero at rho = rho_c/4 |
| symbolic_gr_friedmann_limit | symbolic | yes | for rho_c -> infinity: H^2 -> (8 pi/3) rho (GR Friedmann) |
| symbolic_rho_c_si_form | symbolic | yes | SI energy density rho_c = sqrt(3) c^7/(32 pi^2 gamma^3 hbar G^2) from lambda^2 = 4 sqrt(3) pi gamma l_P^2 |
| interval_rho_c_positive | interval | yes | for gamma=0.2375: rho_c/rho_Pl = 0.409373816478 > 0 |
| critic_effective_model | critic | yes | Scope: effective minisuperspace LQC with dust. gamma is a free Barbero-Immirzi parameter here (illustrative value 0.2375 is common in the literature, not derived). Inverse-volume and higher-curvature corrections are neg… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `2446ca1bb7e07b9788cc470bdb07eded57e597a0d6c5f68bdda472649da8df46`

### C-LQC-2 - The effective dust bounce solution is non-singular, symmetric, matches the analytic solution and approaches GR at low density

**Status:** NUMERICALLY_SUPPORTED

**Statement:** The ODE dx/dtau = sqrt(x^3-1)/x^2 with x(0)=1, x=a/a_min, tau=sqrt(8 pi rho_c/3)(t-t_b), has the exact solution x(tau) = (1 + 9 tau^2/4)^(1/3). Numerically, solve_ivp agrees with this solution, x >= 1, rho/rho_c = x^-3 <= 1, H changes sign at the bounce, and at x=100 the relative deviation of H^2 from GR is 1e-6 = rho/rho_c.

**Assumptions:** Same effective LQC model; Dimensionless Planck units

**Scope:** Numerical support for the effective model's dust bounce; no claim about full quantum gravity.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_ode_matches_analytic_fine | numeric | yes | max relative error between solve_ivp and x(tau)=(1+9 tau^2/4)^(1/3): 4.621e-11 |
| numeric_tolerance_convergence | numeric | yes | error decreases from 2.703e-09 (rtol 1e-8) to 4.621e-11 (rtol 1e-11) |
| numeric_bounce_non_singular | numeric | yes | x_min=1.000000000000, max rho/rho_c=1.000000000000, H changes sign from -0.1310 (contracting) to 0.1310 (expanding) |
| numeric_H_from_ode | numeric | yes | max \|H_ODE - H_analytic\| = 6.732e-11; max invariant violation \|u^2-x^3+1\| = 1.930e-09 |
| numeric_quadrature_bounce_time | numeric | yes | independent quadrature of dtau/dx gives tau(x=20)=59.624752503575 vs analytic 59.624752503563 (abs error 1.246e-11) |
| numeric_gr_limit | numeric | yes | at x=100 (rho/rho_c=1e-6), relative deviation of H^2 from GR is 1.000e-06, equal to rho/rho_c within 1e-15 |
| critic_numeric_parameters | critic | yes | Bounce in Planck units with rho_c > 0 and dust w=0. The integrator starts exactly at x=1 where dx/dtau=0; DOP853 handles the smooth RHS. Results are dimensionless; rescaling to SI multiplies by rho_c(gamma). |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `5a6206940f2b3fda62db3e2d1dec3a5ed56e24ded3bdf6693267ef471010d42b`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-LQC-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-LQC-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 299
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- H^2 = (8 pi G/(3 c^2)) rho (1 - rho/rho_c)
- rho_c = sqrt(3) c^7 / (32 pi^2 gamma^3 hbar G^2) (SI energy density)
- Planck units: rho_c = sqrt(3)/(32 pi^2 gamma^3), a''/a = (4 pi/3) rho (4 rho/rho_c - 1)
- x(tau) = (1 + 9 tau^2/4)^(1/3), x = a/a_min
- The effective LQC dust bounce is non-singular and approaches GR at low density.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 5
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.317 s; max RSS: 124604 KB
- Notes: within targets: runtime 0.32s, max RSS 124604 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Extend to radiation domination and scalar perturbations.
- Check whether the effective bounce is stable under inverse-volume corrections (future task).

## Resource usage

- Daily cycles: 4/12 (remaining today: 8)
- Runtime today: 1.229 s
- LLM calls/tokens today: 4/1024

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-004
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
