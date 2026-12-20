# Verification Report

- Date (UTC): 2026-12-20
- Overall: **PASS**
- Failures: none

## Checks

| Check | Result |
| --- | --- |
| pytest | pass |
| property-based checks | pass |
| experiment re-verification | pass (30 claims) |
| workflow validation | pass (7 workflows) |
| Lean 4 proofs | passed |
| artifact allowlist | pass |

## Experiment re-verification (stored memory vs fresh run)

The fresh run repeats the VerificationEngine + Critic audit path. `Hash match`
compares the stored reproducibility hash with the fresh one, so rewritten
statements or evidence fail even if the status is unchanged.

| Experiment | Claim | Stored | Fresh | Match | Hash match | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| planck_units | C-PLANCK-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 15 |
| planck_units | C-PLANCK-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 9 |
| planck_units | C-PLANCK-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 9 |
| dimensionless_constants | C-CONST-1 | REFUTED | REFUTED | yes | yes | 4 |
| dimensionless_constants | C-CONST-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| dimensionless_constants | C-CONST-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 4 |
| black_hole_thermo | C-BH-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 11 |
| black_hole_thermo | C-BH-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| black_hole_thermo | C-BH-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 4 |
| lqc_bounce | C-LQC-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 10 |
| lqc_bounce | C-LQC-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| spectral_dimension | C-SD-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| spectral_dimension | C-SD-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 4 |
| gauge_noether | C-GAUGE-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| gauge_noether | C-GAUGE-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 5 |
| jacobson_thermo | C-JAC-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 10 |
| causal_set | C-CAUSAL-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 14 |
| causal_set | C-CAUSAL-2 | REFUTED | REFUTED | yes | yes | 15 |
| entanglement | C-ENT-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| entanglement | C-ENT-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| entanglement | C-ENT-3 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| envariance | C-ENV-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 8 |
| envariance | C-ENV-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| envariance | C-ENV-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 9 |
| sm_parameters | C-SM-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 7 |
| sm_parameters | C-SM-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 10 |
| page_curve | C-PAGE-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 7 |
| page_curve | C-PAGE-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_scaling | C-PAGE-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_scaling | C-PAGE-4 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |

## Workflow validation errors

- none

## Experiment errors

- none

## Notes

- This sweep re-runs the deterministic experiments in memory and compares statuses.
- It does not execute untrusted code with write permissions and uses no secrets.
- A passed sweep is not a physical theory; see SCIENTIFIC_STANDARDS.md.
