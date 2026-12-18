# OMEGA FOLLOW-UP TASK PROMPT - T-003: Schwarzschild thermodynamics, Smarr relation and Bekenstein bound

Generated: 2026-12-18 (UTC) | Target cycle: 3 | Prompt kind: executable | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-003 (execution; priority 3; status pending)

## Scientific Goal
This task is executable with the current repository. Verify the leading semiclassical thermodynamics of Schwarzschild black holes: first law, Smarr relation, area law and Bekenstein bound saturation at R=r_s; include a solar-mass numerical illustration.

## Current Research State
- Completed cycles before this task: 1; planning for cycle 3.
- Current focus: Execute T-002: Dismantle the dream: can dimensionless constants come from G, hbar, c alone?.
- Last cycle: completed (task T-001).
- Verified claims in memory: 6; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- r_s = 2 G M / c^2, A = 4 pi r_s^2
- T = hbar c^3 / (8 pi G M k_B)
- S = k_B c^3 A / (4 G hbar) = 4 pi k_B G M^2 / (hbar c)
- d(M c^2) = T dS, M c^2 = 2 T S
- S <= 2 pi k_B R E / (hbar c), saturated at R = r_s

## Known Results
- C-CONST-1 [REFUTED]: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c (task T-002, cycle 2)
- C-CONST-2 [FORMALLY_VERIFIED]: The only dimensionless product of G, hbar and c is 1 (task T-002, cycle 2)
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Concrete Next Steps
- Derive r_s, A, T and S symbolically
- Check first law, Smarr and area law residuals
- Check Bekenstein bound at r_s and 2 r_s
- Compute solar-mass numbers with interval propagation

## Affected Files
- physics/black_hole_thermo.py
- experiments/exp_black_hole.py
- datasets/constants.json

## Expected Scientific Results
- FORMALLY_VERIFIED: identities of leading semiclassical formulas
- NUMERICALLY_SUPPORTED: solar-mass illustration
- HYPOTHESIS remains for full quantum-gravity entropy interpretation

## Mandatory Verification Methods
- Exact symbolic residuals in SymPy
- Exact rational coefficient checks
- 60-digit numerical evaluation for a solar-mass black hole
- Interval arithmetic with G uncertainty
- Critic audit: negative heat capacity, bound saturation scope, semiclassical assumptions

## Abort Criteria
- First law or Smarr residual does not simplify to zero
- Sign error in temperature or entropy
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=2, max_llm_tokens=800; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Assumptions and semiclassical scope stated in report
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
