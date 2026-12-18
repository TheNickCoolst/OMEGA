# OMEGA FOLLOW-UP TASK PROMPT - T-010: Origin of quantum probabilities: envariance and the Born rule

Generated: 2026-12-18 (UTC) | Target cycle: 13 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-010 (implementation; priority 10; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Formalise the envariance argument for the Born rule in a finite-dimensional toy model and test with symbolic/numeric checks which step is an assumption rather than a theorem.

## Current Research State
- Completed cycles before this task: 11; planning for cycle 13.
- Current focus: Implement T-010: Origin of quantum probabilities: envariance and the Born rule.
- Last cycle: completed (task T-009).
- Verified claims in memory: 21; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- A state |psi> = sum_i c_i |s_i> |e_i>
- Unitary swap U_E |e_i> = |e_j>, U_S |s_i> = |s_j>
- Envariance: U_S |psi> = |psi> up to phase after tracing out the environment
- Born rule: p_i = |c_i|^2

## Known Results
- C-GAUGE-1 [FORMALLY_VERIFIED]: The free complex scalar field has a conserved U(1) Noether current on-shell (task T-006, cycle 6)
- C-GAUGE-2 [FORMALLY_VERIFIED]: Local U(1) phase invariance requires a gauge connection; the minimal gauged scalar Lagrangian is locally invariant (task T-006, cycle 6)
- C-JAC-1 [FORMALLY_VERIFIED]: Horizon thermodynamics fixes the Einstein coupling 8 pi G / c^4 under stated equilibrium assumptions (task T-007, cycle 7)
- C-LQC-1 [FORMALLY_VERIFIED]: The effective LQC Friedmann equation for dust has a bounce at rho = rho_c with H = 0 and positive acceleration, and reduces to GR at low density (task T-004, cycle 4)
- C-LQC-2 [NUMERICALLY_SUPPORTED]: The effective dust bounce solution is non-singular, symmetric, matches the analytic solution and approaches GR at low density (task T-004, cycle 4)
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)
- C-SD-1 [NUMERICALLY_SUPPORTED]: On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 within finite-size bias and converges toward d under refinement (task T-005, cycle 5)
- C-SD-2 [NUMERICALLY_SUPPORTED]: An Erdos-Renyi random graph has no stable finite spectral dimension under the same estimator (task T-005, cycle 5)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Implement finite-dimensional envariance algebra symbolically
- Check exact swap invariance for equal-amplitude states
- Identify the minimal extra postulate needed for unequal amplitudes
- Classify the result as NUMERICALLY_SUPPORTED, HYPOTHESIS or CONJECTURE with reasons

## Affected Files
- physics/envariance.py
- experiments/exp_envariance.py
- experiments/registry.py
- tests/test_envariance.py

## Expected Scientific Results
- A precise map of which parts are algebraic identities and which parts are interpretational assumptions

## Mandatory Verification Methods
- Exact symbolic checks of the swap symmetry of entangled states with equal coefficients
- Proof that the symmetry does not extend to unequal coefficients without additional assumptions
- Critic audit: subjective probability interpretation, decision-theoretic assumptions, circularity risk

## Abort Criteria
- The argument silently assumes the Born rule in a swap invariance step
- No formal distinction between theorem and interpretation can be stated
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=4, max_llm_tokens=1500; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- No claim that the Born rule is derived without assumptions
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
