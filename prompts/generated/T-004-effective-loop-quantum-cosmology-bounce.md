# OMEGA FOLLOW-UP TASK PROMPT - T-004: Effective loop quantum cosmology bounce

Generated: 2026-12-18 (UTC) | Target cycle: 4 | Prompt kind: executable | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-004 (execution; priority 4; status pending)

## Scientific Goal
This task is executable with the current repository. Verify symbolically and numerically that the effective flat-FLRW LQC Friedmann equation with dust replaces the big-bang singularity by a bounce at rho_c and reduces to GR at low density.

## Current Research State
- Completed cycles before this task: 2; planning for cycle 4.
- Current focus: Execute T-003: Schwarzschild thermodynamics, Smarr relation and Bekenstein bound.
- Last cycle: completed (task T-002).
- Verified claims in memory: 9; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- H^2 = (8 pi G/(3 c^2)) rho (1 - rho/rho_c)
- rho_c = sqrt(3) c^7 / (32 pi^2 gamma^3 hbar G^2) (SI energy density)
- Planck units: rho_c = sqrt(3)/(32 pi^2 gamma^3), a''/a = (4 pi/3) rho (4 rho/rho_c - 1)
- x(tau) = (1 + 9 tau^2/4)^(1/3), x = a/a_min

## Known Results
- C-BH-1 [FORMALLY_VERIFIED]: Schwarzschild horizon thermodynamics satisfies the first law, the Smarr relation and the area law (task T-003, cycle 3)
- C-BH-2 [FORMALLY_VERIFIED]: The Schwarzschild black hole saturates the Bekenstein bound at R = r_s and lies strictly below it for R > r_s (task T-003, cycle 3)
- C-BH-3 [NUMERICALLY_SUPPORTED]: A solar-mass Schwarzschild black hole has positive entropy and temperature, with S/k_B about 1.05e77 and T about 6.17e-8 K (task T-003, cycle 3)
- C-CONST-1 [REFUTED]: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c (task T-002, cycle 2)
- C-CONST-2 [FORMALLY_VERIFIED]: The only dimensionless product of G, hbar and c is 1 (task T-002, cycle 2)
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Concrete Next Steps
- Derive rho_c and the modified Friedmann equation
- Verify H=0 and a''>0 at rho=rho_c symbolically
- Integrate the smooth (x,u) ODE system across the bounce
- Compare with analytic solution, quadrature and GR limit

## Affected Files
- physics/lqc.py
- simulations/lqc_numeric.py
- experiments/exp_lqc.py

## Expected Scientific Results
- FORMALLY_VERIFIED: algebraic bounce conditions in the effective model
- NUMERICALLY_SUPPORTED: non-singular symmetric bounce
- Not a result of full loop quantum gravity

## Mandatory Verification Methods
- Exact symbolic bounce conditions and GR limit
- Symbolic derivation of Raychaudhuri equation from modified Friedmann
- Numerical integration with DOP853 at two tolerances
- Independent quadrature check of the bounce time
- Critic audit of effective-model scope and gamma

## Abort Criteria
- Bounce solution is singular or rho exceeds rho_c numerically
- ODE error to analytic solution exceeds 1e-6 after tolerance refinement
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=2, max_llm_tokens=800; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Effective-model limitations documented
- All tests pass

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
