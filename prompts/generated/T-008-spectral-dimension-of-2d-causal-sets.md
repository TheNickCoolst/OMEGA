# OMEGA FOLLOW-UP TASK PROMPT - T-008: Spectral dimension of 2D causal sets

Generated: 2026-12-18 (UTC) | Target cycle: 8 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-008 (implementation; priority 8; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend T-005 to causal sets. Construct Poisson sprinklings of 2D Minkowski diamonds for several N, define a diffusion process on the causal order, and test whether the spectral dimension approaches 2 in an intermediate scale window.

## Current Research State
- Completed cycles before this task: 6; planning for cycle 8.
- Current focus: Implement T-007: Thermodynamic derivation of the Einstein equations (Jacobson route).
- Last cycle: completed (task T-006).
- Verified claims in memory: 15; failed approaches: 1.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- Causal order: x < y iff t_y - t_x > |x_y - x_x|
- Sprinkling density rho = N / Vol(diamond)
- Return probability P(sigma) from the order-based walk or comparability graph Laplacian
- d_s = -2 d ln P / d ln sigma

## Known Results
- C-SD-1 [NUMERICALLY_SUPPORTED]: On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 within finite-size bias and converges toward d under refinement (task T-005, cycle 5)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Concrete Next Steps
- Implement sprinkling and comparability graph construction
- Test dense eigvalsh for N up to 1500 and Lanczos for larger N
- Compare at least two diffusion definitions
- Report finite-size scaling honestly; do not tune windows to force d_s = 2

## Affected Files
- simulations/causal_set.py
- experiments/exp_causal_set.py
- experiments/registry.py
- tests/test_causal_set.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: whether 2D causal sets yield d_s approaching 2 for a stated walk definition
- No claim that 4D causal sets yield 4 without a separate 4D study

## Mandatory Verification Methods
- Finite-size scaling over N and sprinkling seed
- Comparison of at least two walk definitions (comparability graph, order-based diffusion)
- Negative controls: random posets or shuffled labels
- Critic audit: finite-size effects, non-manifold-like sprinkled sets, definition dependence

## Abort Criteria
- No stable window exists for any tested walk definition; record as negative result rather than tuning
- Runtime exceeds 600 seconds for N <= 3000
- Memory exceeds 1 GB

## Resource Limits
- max_runtime_seconds=600, max_llm_calls=4, max_llm_tokens=1500; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- All random seeds fixed; parameters bounded
- Negative results documented in failures/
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
