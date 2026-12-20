# Verification Report

- Date (UTC): 2026-12-20
- Overall: **FAIL**
- Failures: experiment re-verification errors

## Checks

| Check | Result |
| --- | --- |
| pytest | pass |
| property-based checks | pass |
| experiment re-verification | FAIL (36 claims) |
| workflow validation | pass (7 workflows) |
| Lean 4 proofs | passed |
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
| entanglement | C-ENT-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 6 |
| entanglement | C-ENT-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| entanglement | C-ENT-3 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| envariance | C-ENV-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 8 |
| envariance | C-ENV-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 6 |
| envariance | C-ENV-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 9 |
| sm_parameters | C-SM-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | yes | yes | 7 |
| sm_parameters | C-SM-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 10 |
| page_curve | C-PAGE-1 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 7 |
| page_curve | C-PAGE-2 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 6 |
| page_curve_scaling | C-PAGE-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 8 |
| page_curve_scaling | C-PAGE-4 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | NO | 6 |
| page_curve_subsystems | C-PAGE-5 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_subsystems | C-PAGE-6 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |
| page_curve_asymptotic | C-PAGE-7 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 10 |
| page_curve_asymptotic | C-PAGE-8 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 7 |
| page_curve_greybody_tripartite | C-PAGE-9 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 8 |
| page_curve_greybody_tripartite | C-PAGE-10 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | yes | yes | 6 |

## Workflow validation errors

- none

## Experiment errors

- C-ENT-1: stored reproducibility hash daa8ec112d91c9c4... does not match fresh deterministic re-run 8490034b5eb819b0... (statement, assumptions, scope or evidence differs)
- C-ENV-3: stored reproducibility hash eb3fad95bc243faf... does not match fresh deterministic re-run 61566cd6d1d4bcff... (statement, assumptions, scope or evidence differs)
- C-PAGE-1: stored reproducibility hash 55bb1cdfac5b3309... does not match fresh deterministic re-run 701a19cf058061fd... (statement, assumptions, scope or evidence differs)
- C-PAGE-2: stored reproducibility hash 689935c7d32f407a... does not match fresh deterministic re-run 2df326d8d5683907... (statement, assumptions, scope or evidence differs)
- C-PAGE-3: stored reproducibility hash 75bef3dd98f2f270... does not match fresh deterministic re-run aab9187d6669a499... (statement, assumptions, scope or evidence differs)
- C-PAGE-4: stored reproducibility hash c5c7dc577ea4cd75... does not match fresh deterministic re-run 2a3042a8cf1b642e... (statement, assumptions, scope or evidence differs)

## Notes

- This sweep re-runs the deterministic experiments in memory and compares statuses.
- It does not execute untrusted code with write permissions and uses no secrets.
- A passed sweep is not a physical theory; see SCIENTIFIC_STANDARDS.md.
