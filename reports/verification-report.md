# Verification Report

- Date (UTC): 2026-12-21
- Overall: **PASS**
- Failures: none

## Checks

| Check | Result |
| --- | --- |
| pytest | pass |
| property-based checks | pass |
| experiment re-verification | pass (44 claims) |
| workflow validation | pass (8 workflows) |
| Lean 4 proofs | skipped |
| artifact allowlist | skipped |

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
| page_curve_subsystems | C-PAGE-5 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_subsystems | C-PAGE-6 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_asymptotic | C-PAGE-7 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 10 |
| page_curve_asymptotic | C-PAGE-8 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 7 |
| page_curve_greybody_tripartite | C-PAGE-9 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_greybody_tripartite | C-PAGE-10 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_large_greybody_four_party | C-PAGE-11 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_large_greybody_four_party | C-PAGE-12 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_greybody_four_five_party | C-PAGE-13 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 10 |
| page_curve_greybody_four_five_party | C-PAGE-14 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 9 |
| page_curve_conditional_information_curves | C-PAGE-15 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 7 |
| page_curve_conditional_information_curves | C-PAGE-16 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_extended_conditional_information_curves | C-PAGE-17 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 7 |
| page_curve_extended_conditional_information_curves | C-PAGE-18 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |

## Workflow validation errors

- none

## Experiment errors

- none

## Notes

- This sweep re-runs the deterministic experiments in memory and compares statuses.
- It does not execute untrusted code with write permissions and uses no secrets.
- A passed sweep is not a physical theory; see SCIENTIFIC_STANDARDS.md.
