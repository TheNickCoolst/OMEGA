# OMEGA FOLLOW-UP TASK PROMPT - T-015: Asymptotic Page-deficit scaling and alternative emission controls

Generated: 2026-12-20 (UTC) | Target cycle: 19 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-015 (implementation; priority 15; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend the random-unitary Page-curve program toward larger Hilbert-space dimensions N=256,512 with matrix-free or Lanczos entropy methods and compare additional emission controls (for example thermal/greybody-inspired or fixed-partition toy emission), while keeping every claim strictly within the toy model and zero-cost limits.

## Current Research State
- Completed cycles before this task: 18; planning for cycle 19.
- Current focus: Implement T-015: Asymptotic Page-deficit scaling and alternative emission controls.
- Last cycle: completed (task T-014).
- Verified claims in memory: 32; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- N = d^K with d=2 and K=8,9 (N=256,512); Page time k_P = K/2
- S_R(k) = -Tr rho_R ln rho_R; Schmidt spectrum from singular values of psi_k (B_k x R_k)
- Peak deficit Delta(K) = min(k,K-k) ln d - mean S_R(k) at k=K/2
- Control: fixed-partition or thermal/greybody-inspired toy emission with explicit assumptions

## Known Results
- C-PAGE-1 [NUMERICALLY_SUPPORTED]: Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover (task T-012, cycle 16)
- C-PAGE-2 [NUMERICALLY_SUPPORTED]: The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step (task T-012, cycle 16)
- C-PAGE-3 [NUMERICALLY_SUPPORTED]: Finite-size scaling of the random-unitary Page curve matches the exact Page average within the tested model (task T-013, cycle 17)
- C-PAGE-5 [NUMERICALLY_SUPPORTED]: Subsystem-resolved radiation entropy, mutual information and purity show internal scrambling in the unitary toy model (task T-014, cycle 18)
- C-PAGE-6 [NUMERICALLY_SUPPORTED]: The product/reset control has zero radiation mutual information and separates scrambling from product emission (task T-014, cycle 18)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Implement matrix-free or Lanczos-based Schmidt entropy for K=8,9 (N=256,512)
- Cross-check the new entropy method against exact dense spectra at N=16..128
- Measure the Page deficit and its seed standard error at larger N
- Implement an alternative toy emission control and separate it from the random-unitary and reset controls
- Report toy-model results and keep physical interpretation HYPOTHESIS

## Affected Files
- simulations/page_curve.py
- experiments/exp_page_curve.py
- experiments/registry.py
- tests/test_page_curve.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: whether the finite-size Page-deficit trend persists at N=256,512 within the tested model
- NUMERICALLY_SUPPORTED: an alternative control separates emission assumptions
- HYPOTHESIS remains for any physical interpretation

## Mandatory Verification Methods
- Deterministic seeds and standard errors; deterministic rerun check
- Cross-check dense (small N) and matrix-free/Lanczos (large N) entropies on overlapping N
- At least one alternative control; Critic audit of scope and numerical convergence
- No physical Hawking, quantum-gravity or information-paradox claim

## Abort Criteria
- The claimed scaling trend is not stable across seeds, N or method (dense vs matrix-free)
- Runtime exceeds 600 seconds
- Any physical interpretation is stated without explicit toy-model scope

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
