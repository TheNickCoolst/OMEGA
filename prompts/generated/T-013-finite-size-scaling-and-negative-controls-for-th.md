# OMEGA FOLLOW-UP TASK PROMPT - T-013: Finite-size scaling and negative controls for the random-unitary Page curve

Generated: 2026-12-20 (UTC) | Target cycle: 17 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-013 (implementation; priority 13; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend T-012 by measuring how the random-unitary Page curve and its peak entropy deficit scale with Hilbert-space dimension N=16,32,64,128, and compare against a monotonic non-unitary emission control to identify which toy assumptions produce the turnover.

## Current Research State
- Completed cycles before this task: 16; planning for cycle 17.
- Current focus: Implement T-013: Finite-size scaling and negative controls for the random-unitary Page curve.
- Last cycle: completed (task T-012).
- Verified claims in memory: 28; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- N = d^K with d=2 and K=4,5,6,7 (N=16,32,64,128)
- Page time k_P = K/2 with dim B_k = dim R_k = sqrt(N)
- S_R(k) = -Tr rho_R ln rho_R; mean and standard error over fixed seeds
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2

## Known Results
- C-PAGE-1 [NUMERICALLY_SUPPORTED]: Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover (task T-012, cycle 16)
- C-PAGE-2 [NUMERICALLY_SUPPORTED]: The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step (task T-012, cycle 16)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Extend the T-012 simulation to N=16,32,64,128 with the same Haar-unitary emission model
- Estimate the peak entropy deficit and its seed standard error as a function of N
- Implement at least one control that fails to turn over or does not recover purity
- Report finite-size results and limits without claiming a physical Page curve derivation

## Affected Files
- simulations/page_curve.py
- experiments/exp_page_curve.py
- experiments/registry.py
- tests/test_page_curve.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: whether the peak entropy deficit approaches the expected Page correction as N grows under the tested model
- NUMERICALLY_SUPPORTED: a control separates unitary turnover from monotonic emission
- HYPOTHESIS remains for any physical interpretation

## Mandatory Verification Methods
- Fixed seeds and standard errors for each N; deterministic re-run check
- Compare exact dense entropies with the Schmidt bound and check scaling of the peak deficit
- Negative control: non-unitary or fixed-partition emission that removes the turnover
- Critic audit: finite-size effects, seed count, no physical Hawking or paradox claim

## Abort Criteria
- A claimed scaling exponent or deficit trend is not stable across seeds or N
- Runtime exceeds 600 seconds
- Any control or scaling claim is stated without explicit toy-model scope

## Resource Limits
- max_runtime_seconds=600, max_llm_calls=4, max_llm_tokens=1500; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- All random seeds fixed; parameters bounded
- Toy-model scope documented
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
