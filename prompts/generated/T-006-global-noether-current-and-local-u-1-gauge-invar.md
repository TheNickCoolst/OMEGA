# OMEGA FOLLOW-UP TASK PROMPT - T-006: Global Noether current and local U(1) gauge invariance

Generated: 2026-12-18 (UTC) | Target cycle: 6 | Prompt kind: executable | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-006 (execution; priority 6; status pending)

## Scientific Goal
This task is executable with the current repository. Verify symbolically the conserved U(1) Noether current of a complex scalar doublet and show that local phase invariance requires a gauge connection.

## Current Research State
- Completed cycles before this task: 4; planning for cycle 6.
- Current focus: Execute T-005: Spectral dimension of discrete toy geometries.
- Last cycle: completed (task T-004).
- Verified claims in memory: 13; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- L = (1/2)[(d_t phi1)^2 + (d_t phi2)^2 - (d_x phi1)^2 - (d_x phi2)^2] - (m^2/2)(phi1^2 + phi2^2)
- j^t = phi1 d_t phi2 - phi2 d_t phi1, j^x = phi2 d_x phi1 - phi1 d_x phi2
- D_mu = d_mu + i q A_mu, A_mu -> A_mu - d_mu alpha
- L_gauged = (1/2) sum_a (D_t phi_a)^2 - (1/2) sum_a (D_x phi_a)^2 - (m^2/2) sum_a phi_a^2 - (1/4) F_tx^2

## Known Results
- C-CONST-1 [REFUTED]: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c (task T-002, cycle 2)
- C-CONST-2 [FORMALLY_VERIFIED]: The only dimensionless product of G, hbar and c is 1 (task T-002, cycle 2)
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)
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
- Verify global invariance and on-shell current conservation
- Verify divergence identity and rotating wave solution
- Compute local phase variation with and without gauge field
- Record scope limits

## Affected Files
- physics/gauge_noether.py
- experiments/exp_gauge.py

## Expected Scientific Results
- FORMALLY_VERIFIED: global Noether current conservation
- FORMALLY_VERIFIED: minimal coupling restores local U(1) invariance
- Not a derivation of the Standard Model gauge group

## Mandatory Verification Methods
- Symbolic variation under constant and spacetime-dependent phase rotation
- Exact on-shell divergence identity
- Exact rotating plane-wave solution with constant current
- Critic scope: toy Abelian model, no Standard Model gauge group derivation

## Abort Criteria
- Gauged local variation does not simplify to zero
- Ungauged local variation receives no derivative-of-alpha terms
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=2, max_llm_tokens=800; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Scope note distinguishes toy model from Standard Model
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
