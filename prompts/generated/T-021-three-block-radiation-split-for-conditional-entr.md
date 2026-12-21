# OMEGA FOLLOW-UP TASK PROMPT - T-021: Three-block radiation split for conditional entropy, mutual information and chain-rule curves under toy greybody partial mixing

Generated: 2026-12-21 (UTC) | Target cycle: 26 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-021 (implementation; priority 21; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend the T-019/T-020 conditional entropy and mutual information curve analysis to a three-block radiation split A|B|C at N=1024,2048 under toy greybody partial mixing, test chain-rule identities and p_mix dependence, validate with dense cross-checks at small N, and keep all physical interpretation HYPOTHESIS; strictly within the finite-dimensional toy model.

## Current Research State
- Completed cycles before this task: 24; planning for cycle 26.
- Current focus: No pending task: add a new research task to memory/task_queue.json.
- Last cycle: completed (task T-020).
- Verified claims in memory: 44; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- Three-block split of emitted radiation A|B|C with D=B_k the remaining black hole
- Conditional entropy S(A|BC)=S(ABC)-S(BC), mutual information I(A:BC)=S(A)+S(BC)-S(ABC), and chain rule I(A:BC)=I(A:B)+I(A:C|B)
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Seed-averaged conditional entropy, mutual information and chain-rule curves versus step k and p_mix at N=1024,2048 with dense cross-checks at small N=16..128

## Known Results
- C-PAGE-1 [NUMERICALLY_SUPPORTED]: Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover (task T-012, cycle 16)
- C-PAGE-17 [NUMERICALLY_SUPPORTED]: Extended radiation partitions and larger K preserve pure-state identities and dense cross-checks for conditional entropy and mutual information curves (task T-020, cycle 24)
- C-PAGE-18 [NUMERICALLY_SUPPORTED]: Extended-partition and larger-K conditional entropy and mutual information curves grow strictly with p_mix and with step k under toy partial mixing (task T-020, cycle 24)
- C-PAGE-2 [NUMERICALLY_SUPPORTED]: The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step (task T-012, cycle 16)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Implement matrix-free greybody-inspired trajectories and three-block reductions A|B|C at K=10,11 across the p_mix grid
- Measure seed-averaged conditional entropy, mutual information and chain-rule curves versus step k and p_mix
- Cross-check all subsets against dense diagonalization at small N and exact complement identities at larger N
- Report toy-model results and keep every physical interpretation HYPOTHESIS

## Affected Files
- simulations/page_curve.py
- experiments/exp_page_curve.py
- experiments/registry.py
- tests/test_page_curve.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: three-block conditional entropy, mutual information and chain-rule identities under toy greybody partial mixing
- NUMERICALLY_SUPPORTED or REFUTED: whether the p_mix dependence of these curves is stable across seeds and K
- HYPOTHESIS remains for any physical interpretation

## Mandatory Verification Methods
- Deterministic seeds and standard errors; deterministic rerun check
- Direct dense cross-check of all seven nonempty proper subsets of A|B|C|D at small N=16..128
- Exact pure-state complement identities and chain-rule residuals at larger N=1024,2048
- Critic audit of scope, toy-model assumptions and partition definitions; no physical claim

## Abort Criteria
- Three-block conditional entropy or mutual information curves are not stable across seeds or K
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
