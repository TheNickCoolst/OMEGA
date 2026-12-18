# Research Cycle 0003 - T-003: Schwarzschild thermodynamics, Smarr relation and Bekenstein bound

- Date (UTC): 2026-12-18T15:14:16+00:00
- Task: T-003 (priority 3)
- Status: **completed**
- Runtime: 0.378 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=296, fallbacks=0
- Report files: theory theories/T-003-schwarzschild-thermodynamics-and-the-bekenstein.md; dashboard data rebuilt separately
- Next task: T-004 - Effective loop quantum cosmology bounce (executable); prompt: `prompts/generated/T-004-effective-loop-quantum-cosmology-bounce.md`

## Objective

Verify the leading semiclassical thermodynamics of Schwarzschild black holes: first law, Smarr relation, area law and Bekenstein bound saturation at R=r_s; include a solar-mass numerical illustration.

## Equations

- r_s = 2 G M / c^2, A = 4 pi r_s^2
- T = hbar c^3 / (8 pi G M k_B)
- S = k_B c^3 A / (4 G hbar) = 4 pi k_B G M^2 / (hbar c)
- d(M c^2) = T dS, M c^2 = 2 T S
- S <= 2 pi k_B R E / (hbar c), saturated at R = r_s

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-BH-1: Schwarzschild horizon thermodynamics satisfies the first law, the Smarr relatio… | **FORMALLY_VERIFIED** | Identities of the leading semiclassical formulas. They do not prove that the entropy is exactly area/4 in ful… | `299c56ed44fa9d32` |
| C-BH-2: The Schwarzschild black hole saturates the Bekenstein bound at R = r_s and lies… | **FORMALLY_VERIFIED** | Exact statement about the leading formulas; the Bekenstein bound itself is a conjecture-level entropy bound, … | `680840117091b5c8` |
| C-BH-3: A solar-mass Schwarzschild black hole has positive entropy and temperature, wit… | **NUMERICALLY_SUPPORTED** | Numerical illustration, not an observational result. | `6daad846f2c3e0ca` |

### C-BH-1 - Schwarzschild horizon thermodynamics satisfies the first law, the Smarr relation and the area law

**Status:** FORMALLY_VERIFIED

**Statement:** For the Schwarzschild metric with r_s = 2GM/c^2, A = 4 pi r_s^2 = 16 pi G^2 M^2/c^4, T = hbar c^3/(8 pi G M k_B) and S = k_B c^3 A/(4 G hbar) = 4 pi k_B G M^2/(hbar c): d(M c^2) = T dS, M c^2 = 2 T S, and S = k_B A/(4 l_P^2) with l_P^2 = hbar G/c^3.

**Assumptions:** Static Schwarzschild geometry in general relativity; Semiclassical QFT on a fixed background (Hawking temperature); Leading Bekenstein-Hawking area entropy; no quantum-gravity corrections

**Scope:** Identities of the leading semiclassical formulas. They do not prove that the entropy is exactly area/4 in full quantum gravity.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_area_formula | symbolic | yes | area_formula: exact residual 0 |
| symbolic_entropy_simplified | symbolic | yes | entropy_simplified: exact residual 0 |
| symbolic_first_law | symbolic | yes | first_law: exact residual 0 |
| symbolic_smarr_relation | symbolic | yes | smarr_relation: exact residual 0 |
| symbolic_bekenstein_saturation_at_horizon | symbolic | yes | bekenstein_saturation_at_horizon: exact residual 0 |
| symbolic_area_law | symbolic | yes | area_law: exact residual 0 |
| symbolic_bekenstein_double_radius | symbolic | yes | bekenstein_double_radius: exact residual 0 |
| exact_first_law_coefficient | exact | yes | T*S = (hbar c^3/(8 pi G M k_B)) * (4 pi k_B G M^2/(hbar c)) = M c^2 / 2 exactly; dE/dM = c^2 = T dS/dM |
| critic_negative_heat_capacity | critic | yes | dT/dM = -T/M < 0 for M>0; dS/dM = 2 S/M > 0. The horizon is thermodynamically unstable in isolation (negative heat capacity). |
| critic_assumptions | critic | yes | Assumptions: semiclassical QFT on a fixed Schwarzschild background, leading area entropy, thermodynamic equilibrium, no species/greybody corrections, no quantum-gravity corrections. The first law and Smarr relation are … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `299c56ed44fa9d32555b0c6f91cfca4cc06a561e3f17244afcc46440aeef6128`

### C-BH-2 - The Schwarzschild black hole saturates the Bekenstein bound at R = r_s and lies strictly below it for R > r_s

**Status:** FORMALLY_VERIFIED

**Statement:** With S = 4 pi k_B G M^2/(hbar c), E = M c^2 and R = r_s = 2GM/c^2, the Bekenstein bound S <= 2 pi k_B R E/(hbar c) is saturated exactly; at R = 2 r_s the bound equals 2S.

**Assumptions:** Bekenstein entropy bound as stated; R is an enclosing radius for the system

**Scope:** Exact statement about the leading formulas; the Bekenstein bound itself is a conjecture-level entropy bound, not derived here from quantum gravity.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_bound_at_horizon | symbolic | yes | 2 pi k_B R E/(hbar c) at R=r_s equals S exactly: S = 4 pi k_B G M^2/(hbar c) |
| symbolic_margin_2r_s | symbolic | yes | at R = 2 r_s the Bekenstein bound equals 2S, so S < bound strictly for R > r_s |
| symbolic_area_law | symbolic | yes | S = k_B A/(4 l_P^2) with l_P^2 = hbar G / c^3 |
| exact_bound_ratio | exact | yes | the Bekenstein bound divided by S equals 1 at R=r_s (saturation) |
| critic_bound_scope | critic | yes | Saturation is specific to evaluating the bound at the Schwarzschild radius. The Bekenstein bound uses an enclosing radius R; for R < r_s the bound would be violated, which is excluded because the horizon radius is the m… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `680840117091b5c8e6bfcc39b33475d636879db85ebfd765128f723a61f07291`

### C-BH-3 - A solar-mass Schwarzschild black hole has positive entropy and temperature, with S/k_B about 1.05e77 and T about 6.17e-8 K

**Status:** NUMERICALLY_SUPPORTED

**Statement:** Using GM_sun = 1.3271244e20 m^3/s^2 (IAU 2015) and CODATA 2022 constants, M_sun = GM_sun/G, T = hbar c^3/(8 pi GM_sun k_B), S/k_B = 4 pi k_B GM_sun^2/(hbar c G). Interval arithmetic confirms positivity and G-uncertainty propagation.

**Assumptions:** IAU 2015 nominal solar mass parameter; CODATA 2022 G, h, c, k_B

**Scope:** Numerical illustration, not an observational result.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_solar_mass_positive | numeric | yes | M_sun = 1.9884098707e+30 kg; r_s = 2953.2500761 m; T_H = 6.17026041096e-8 K; S/k_B = 1.04889144785e+77; S = 1.51323049024e+77 bits |
| interval_positive_entropy_temperature | interval | yes | interval arithmetic confirms S>0 and T>0; S/k_B lies in [1.048868e+77, 1.048915e+77] |
| critic_solar_mass_example | critic | yes | solar-mass example uses the IAU 2015 nominal GM_sun and CODATA 2022 G; it is an order-of-magnitude consistency illustration, not a prediction of an observed black hole. |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `6daad846f2c3e0caaea4920b5ba29df131ae0d8874bc19f2d1a98252b3bcbaa7`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-BH-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-BH-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-BH-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 296
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- r_s = 2 G M / c^2, A = 4 pi r_s^2
- T = hbar c^3 / (8 pi G M k_B)
- S = k_B c^3 A / (4 G hbar) = 4 pi k_B G M^2 / (hbar c)
- d(M c^2) = T dS, M c^2 = 2 T S
- S <= 2 pi k_B R E / (hbar c), saturated at R = r_s
- Leading Schwarzschild thermodynamics satisfies dE = T dS and the Smarr relation.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 5
- Verification methods: 5
- Issues: none

## Theoretical Physics review

- Claims checked: 3
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.295 s; max RSS: 123764 KB
- Notes: within targets: runtime 0.29s, max RSS 123764 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Derive the Einstein equations from horizon thermodynamics (Jacobson 1995) as T-007.
- Study corrections to the area law and the information paradox as T-012.

## Resource usage

- Daily cycles: 3/12 (remaining today: 9)
- Runtime today: 0.852 s
- LLM calls/tokens today: 3/725

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-003
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
