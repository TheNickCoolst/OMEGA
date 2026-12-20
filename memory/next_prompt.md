# OMEGA FOLLOW-UP TASK PROMPT - T-014: Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation

Generated: 2026-12-20 (UTC) | Target cycle: 18 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-014 (implementation; priority 14; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Extend the random-unitary evaporation toy model to subsystem-resolved radiation entropies and scrambling diagnostics (for example mutual information between complementary radiation subsets and subsystem purity) and compare with a product/reset control, while stating clearly that no physical Hawking or quantum-gravity claim is made.

## Current Research State
- Completed cycles before this task: 17; planning for cycle 18.
- Current focus: Implement T-014: Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation.
- Last cycle: completed (task T-013).
- Verified claims in memory: 30; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- Radiation R_k = E_1 ... E_k; for a subset A of emitted qubits, S_A = -Tr rho_A ln rho_A
- Mutual information I(A:B) = S_A + S_B - S_{AB} for complementary radiation subsets
- Scrambling diagnostic: subsystem purity Tr(rho_A^2) and its deviation from the maximally mixed value

## Known Results
- C-PAGE-1 [NUMERICALLY_SUPPORTED]: Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover (task T-012, cycle 16)
- C-PAGE-2 [NUMERICALLY_SUPPORTED]: The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step (task T-012, cycle 16)
- C-PAGE-3 [NUMERICALLY_SUPPORTED]: Finite-size scaling of the random-unitary Page curve matches the exact Page average within the tested model (task T-013, cycle 17)
- C-PAGE-4 [NUMERICALLY_SUPPORTED]: A non-unitary reset control removes the toy Page turnover and fails to recover global purity (task T-013, cycle 17)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Define radiation subsets and compute subsystem entropies and mutual information in the T-012/T-013 model
- Measure how subsystem entropies and mutual information scale with emitted fraction and N
- Implement a product or reset control without scrambling
- Report toy-model results and keep physical interpretation HYPOTHESIS

## Affected Files
- simulations/page_curve.py
- experiments/exp_page_curve.py
- experiments/registry.py
- tests/test_page_curve.py

## Expected Scientific Results
- NUMERICALLY_SUPPORTED or REFUTED: whether subsystem entropies and mutual information show scrambling in the tested toy model
- NUMERICALLY_SUPPORTED: a control separates scrambling from product or reset emission
- HYPOTHESIS remains for any physical interpretation

## Mandatory Verification Methods
- Fixed seeds and standard errors for subsystem entropies, mutual information and purities
- Check purity, complement and mutual-information identities with exact dense entropies for small N
- Negative control: product or reset emission with no scrambling
- Critic audit: toy model only, finite-size effects, no physical Hawking or paradox claim

## Abort Criteria
- A claimed scrambling or subsystem trend is not stable across seeds or N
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
