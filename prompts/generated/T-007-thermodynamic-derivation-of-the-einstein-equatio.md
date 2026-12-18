# OMEGA FOLLOW-UP TASK PROMPT - T-007: Thermodynamic derivation of the Einstein equations (Jacobson route)

Generated: 2026-12-18 (UTC) | Target cycle: 8 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-007 (implementation; priority 7; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Re-derive the Einstein equations from delta Q = T dS at a local Rindler horizon with Unruh temperature and Bekenstein-Hawking entropy; verify algebraically that the entropy density eta = k_B c^3/(4 G hbar) fixes the Einstein coupling 8 pi G/c^4 and that the result is fixed only up to a cosmological constant term.

## Current Research State
- Completed cycles before this task: 6; planning for cycle 8.
- Current focus: Implement T-007: Thermodynamic derivation of the Einstein equations (Jacobson route).
- Last cycle: completed (task T-006).
- Verified claims in memory: 15; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- delta Q = integral T_ab k^a k^b dlambda dA
- dS = eta delta A, eta = k_B c^3/(4 G hbar)
- T = hbar a / (2 pi c k_B) (Unruh temperature of a local Rindler horizon)
- For all null k: (R_ab - 1/2 R g_ab + Lambda g_ab - 8 pi G/c^4 T_ab) k^a k^b = 0 implies the Einstein equations up to a trace term

## Known Results
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)
- C-GAUGE-1 [FORMALLY_VERIFIED]: The free complex scalar field has a conserved U(1) Noether current on-shell (task T-006, cycle 6)
- C-GAUGE-2 [FORMALLY_VERIFIED]: Local U(1) phase invariance requires a gauge connection; the minimal gauged scalar Lagrangian is locally invariant (task T-006, cycle 6)
- C-LQC-1 [FORMALLY_VERIFIED]: The effective LQC Friedmann equation for dust has a bounce at rho = rho_c with H = 0 and positive acceleration, and reduces to GR at low density (task T-004, cycle 4)
- C-LQC-2 [NUMERICALLY_SUPPORTED]: The effective dust bounce solution is non-singular, symmetric, matches the analytic solution and approaches GR at low density (task T-004, cycle 4)
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)
- C-SD-1 [NUMERICALLY_SUPPORTED]: On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 within finite-size bias and converges toward d under refinement (task T-005, cycle 5)
- C-SD-2 [NUMERICALLY_SUPPORTED]: An Erdos-Renyi random graph has no stable finite spectral dimension under the same estimator (task T-005, cycle 5)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Concrete Next Steps
- Search the literature for the exact Jacobson 1995 conventions; record only sources actually checked
- Implement physics/jacobson_thermo.py with symbolic null-vector projection algebra in a local Rindler patch
- Verify the relation between theta, lambda, acceleration a and the T dS coefficient
- Add critic checks for non-equilibrium entropy production and for the integration constant
- Register the experiment and run python scripts/run_cycle.py --task-id T-007

## Affected Files
- physics/jacobson_thermo.py
- experiments/exp_jacobson.py
- experiments/registry.py
- tests/test_jacobson.py
- theories/
- memory/task_queue.json

## Expected Scientific Results
- FORMALLY_VERIFIED for the algebraic coefficient matching under stated assumptions
- HYPOTHESIS for the claim that nature realises the thermodynamic equilibrium conditions
- A clear list of assumptions that a full quantum-gravity derivation must replace

## Mandatory Verification Methods
- Symbolic derivation of the null-null projection and coefficient matching
- Dimensional analysis of every term
- Exact check that the coefficient eta = 1/4 in Planck units yields 8 pi G/c^4
- Check of the local Rindler expansion theta = a lambda and Unruh temperature factors
- Critic audit: equilibrium assumption, entropy functional, non-equilibrium terms, cosmological constant integration constant

## Abort Criteria
- Coefficient matching fails by more than an exact rational factor
- Derivation requires an unstated assumption; in that case classify the physical implication as HYPOTHESIS
- Runtime exceeds 600 seconds

## Resource Limits
- max_runtime_seconds=600, max_llm_calls=4, max_llm_tokens=1500; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Derivation is symbolic and reproducible; assumptions listed
- Do not claim a full quantum-gravity derivation
- All tests pass; update CLAUDE.md memory checkpoint

## Agent Role Assignments
- **Director**: Confirm priority, keep this prompt authoritative, update memory at the end.
- **Mathematics Agent**: Check the stated equations, exact algebra and proof obligations; add symbolic or formal checks where needed.
- **Theoretical Physics Agent**: Audit physical assumptions, units, limits and the scope of every interpretation.
- **Discovery Agent**: Propose at most one falsifiable hypothesis variant; mark it HYPOTHESIS until checked. Do not assert results.
- **Simulation Agent**: Implement bounded deterministic numerics with fixed seeds; record runtime and memory.
- **Verification Agent**: Run all mandatory checks through VerificationEngine; attach a reproducibility hash.
- **Critic Agent**: Try to refute the claim: edge cases, hidden assumptions, counterexamples, numerical instability, scope overreach.
- **Optimization Agent**: Profile runtime and memory; keep experiments inside the resource limits; suggest bounded improvements.
- **Infrastructure Agent**: Check memory schema, budget, workflow validation and that the publication split is intact.
- **Archivist**: Write the report, update verified_results, hypotheses, failures, checkpoint and the next prompt.

## Handoff
1. Read memory/research_state.json, memory/checkpoint.json, memory/task_queue.json, memory/verified_results.json, memory/failed_approaches.json.
2. Check the daily budget in memory/resource_usage.json.
3. Implement or execute only this task, then run the cycle; the Archivist updates memory and generates the next prompt.
4. Push verified work; autonomous cycles use research branch -> PR -> verification -> auto-merge.
5. A passed test is not a physical theory. State assumptions and scope in every claim.
