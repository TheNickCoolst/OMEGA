# OMEGA FOLLOW-UP TASK PROMPT - T-005: Spectral dimension of discrete toy geometries

Generated: 2026-12-18 (UTC) | Target cycle: 5 | Prompt kind: executable | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-005 (execution; priority 5; status pending)

## Scientific Goal
This task is executable with the current repository. Validate the heat-kernel spectral dimension estimator on periodic lattices in d=2,3,4, study finite-size convergence, and run a negative control on Erdos-Renyi random graphs.

## Current Research State
- Completed cycles before this task: 3; planning for cycle 5.
- Current focus: Execute T-004: Effective loop quantum cosmology bounce.
- Last cycle: completed (task T-003).
- Verified claims in memory: 11; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- P(sigma) = (1/N) sum_i exp(-sigma mu_i)
- d_s = -2 d ln P(sigma) / d ln sigma
- lattice Laplacian eigenvalues mu_k = (2/d) sum_j (1 - cos k_j)

## Known Results
- C-BH-2 [FORMALLY_VERIFIED]: The Schwarzschild black hole saturates the Bekenstein bound at R = r_s and lies strictly below it for R > r_s (task T-003, cycle 3)
- C-BH-3 [NUMERICALLY_SUPPORTED]: A solar-mass Schwarzschild black hole has positive entropy and temperature, with S/k_B about 1.05e77 and T about 6.17e-8 K (task T-003, cycle 3)
- C-CONST-1 [REFUTED]: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c (task T-002, cycle 2)
- C-CONST-2 [FORMALLY_VERIFIED]: The only dimensionless product of G, hbar and c is 1 (task T-002, cycle 2)
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)
- C-LQC-1 [FORMALLY_VERIFIED]: The effective LQC Friedmann equation for dust has a bounce at rho = rho_c with H = 0 and positive acceleration, and reduces to GR at low density (task T-004, cycle 4)
- C-LQC-2 [NUMERICALLY_SUPPORTED]: The effective dust bounce solution is non-singular, symmetric, matches the analytic solution and approaches GR at low density (task T-004, cycle 4)
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Concrete Next Steps
- Compute return probabilities for d=2,3,4 lattices
- Fit d_s in sigma in [10, L^2/25]
- Run d=4 and d=3 refinement scans
- Run ER graph negative control and finite-size abuse check

## Affected Files
- simulations/spectral_dimension.py
- experiments/exp_spectral.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED: estimator recovers d within finite-size bias
- NUMERICALLY_SUPPORTED: ER graphs have no stable finite d_s
- No claim about full quantum gravity

## Mandatory Verification Methods
- Deterministic eigenvalue computation (NumPy FFT-free explicit spectrum)
- Fit-window stability and lattice refinement scans
- Negative control: Erdos-Renyi graph with fixed seed
- Finite-size abuse check: window beyond L^2 must break the estimator
- Critic scope check: toy geometry only

## Abort Criteria
- Lattice d_s deviates from d by more than 6% in the declared window
- Convergence is non-monotone under refinement
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=2, max_llm_tokens=800; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Simulation parameters bounded and documented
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
