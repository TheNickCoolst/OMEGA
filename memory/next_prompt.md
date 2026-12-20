# OMEGA FOLLOW-UP TASK PROMPT - T-017: Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model

Generated: 2026-12-20 (UTC) | Target cycle: 21 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-017 (implementation; priority 17; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend the T-016 toy greybody-inspired partial-mixing control to larger dimensions N=1024,2048 (K=10,11) with matrix-free methods, compare the p_mix dependence across N, and test four-party entropy inequalities for a split of the toy radiation plus remaining black hole, keeping every claim strictly within the toy model and zero-cost limits.

## Current Research State
- Completed cycles before this task: 20; planning for cycle 21.
- Current focus: Implement T-017: Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model.
- Last cycle: completed (task T-016).
- Verified claims in memory: 36; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- N = d^K with d=2 and K=10,11 (N=1024,2048); matrix-free state psi_k of shape (dim B_k, dim R_k)
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Central seed-averaged entropy S_c(p_mix) and observed Schmidt-bound deficit versus p_mix at K=10,11, compared with K=6,8
- Four-party toy entropy combinations for a split of radiation and remaining black hole: strong subadditivity I(A:BC) <= I(A:B)+I(A:C), weak monotonicity, and Shannon-type inequality residuals with fixed seeds

## Known Results
- C-PAGE-1 [NUMERICALLY_SUPPORTED]: Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover (task T-012, cycle 16)
- C-PAGE-10 [NUMERICALLY_SUPPORTED]: Tripartite information vanishes in the pure toy state while nonzero radiation-black-hole mutual informations satisfy exact identities (task T-016, cycle 20)
- C-PAGE-2 [NUMERICALLY_SUPPORTED]: The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step (task T-012, cycle 16)
- C-PAGE-7 [NUMERICALLY_SUPPORTED]: Matrix-free Lanczos entropy confirms the finite-size Page-deficit trend at N=256,512 (task T-015, cycle 19)
- C-PAGE-8 [NUMERICALLY_SUPPORTED]: The fixed-partition unitary control preserves purity and unitarity but produces zero radiation entropy (task T-015, cycle 19)
- C-PAGE-9 [NUMERICALLY_SUPPORTED]: Greybody-inspired partial mixing reduces the toy radiation entropy monotonically with p_mix while preserving purity (task T-016, cycle 20)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Implement matrix-free greybody-inspired trajectories at K=10,11 (N=1024,2048) with full-basis Lanczos entropies
- Cross-check the step kernels and entropies against dense calculations at N=16..128
- Test four-party Shannon-type entropy inequalities and residuals for a split of radiation and the remaining black hole
- Report finite-N and finite-size results and keep every physical interpretation HYPOTHESIS

## Affected Files
- simulations/page_curve.py
- experiments/exp_page_curve.py
- experiments/registry.py
- tests/test_page_curve.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: whether the monotone toy p_mix dependence persists at N=1024,2048 within the tested model
- NUMERICALLY_SUPPORTED or REFUTED: four-party toy entropy inequality checks with measured seed-averaged residuals
- HYPOTHESIS remains for any physical interpretation

## Mandatory Verification Methods
- Deterministic seeds and standard errors; deterministic rerun check
- Cross-check dense and matrix-free/Lanczos reduced-state entropies on overlapping N=16..128
- Direct dense cross-check of four-party reduced matrices at small N and exact purity-based identities at larger N
- Critic audit of scope, toy-model assumptions and numerical convergence; no physical claim

## Abort Criteria
- The p_mix trend or four-party inequality residuals are not stable across seeds or N
- Runtime exceeds 600 seconds
- Any physical greybody, Hawking, quantum-gravity or information-paradox interpretation is stated without explicit toy-model scope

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
