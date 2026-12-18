# Verification Report

- Date (UTC): 2026-12-18
- Overall: **PASS**
- Failures: none

## Checks

| Check | Result |
| --- | --- |
| pytest | pass |
| property-based checks | pass |
| experiment re-verification | pass (15 claims) |
| workflow validation | pass (7 workflows) |
| Lean 4 proofs | passed |
| artifact allowlist | skipped |

## Experiment re-verification (stored memory vs fresh run)

| Experiment | Claim | Stored | Fresh | Match | Checks |
| --- | --- | --- | --- | --- | --- |
| planck_units | C-PLANCK-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 14 |
| planck_units | C-PLANCK-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 8 |
| planck_units | C-PLANCK-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 8 |
| dimensionless_constants | C-CONST-1 | REFUTED | REFUTED | yes | 3 |
| dimensionless_constants | C-CONST-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 5 |
| dimensionless_constants | C-CONST-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 3 |
| black_hole_thermo | C-BH-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 10 |
| black_hole_thermo | C-BH-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 5 |
| black_hole_thermo | C-BH-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 3 |
| lqc_bounce | C-LQC-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 9 |
| lqc_bounce | C-LQC-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 7 |
| spectral_dimension | C-SD-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 7 |
| spectral_dimension | C-SD-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | 3 |
| gauge_noether | C-GAUGE-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 5 |
| gauge_noether | C-GAUGE-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | 4 |

## Workflow validation errors

- none

## Experiment errors

- none

## Notes

- This sweep re-runs the deterministic experiments in memory and compares statuses.
- It does not execute untrusted code with write permissions and uses no secrets.
- A passed sweep is not a physical theory; see SCIENTIFIC_STANDARDS.md.
