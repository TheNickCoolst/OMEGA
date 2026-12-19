# OMEGA FOLLOW-UP TASK PROMPT - T-011: Dimensionless parameters of the Standard Model: inventory and structural origin

Generated: 2026-12-19 (UTC) | Target cycle: 15 | Prompt kind: implementation | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-011 (implementation; priority 11; status proposed)

## Scientific Goal
This task is PROPOSED and has no executable experiment yet. Implement it completely, then execute it through the research cycle. Build a sourced inventory of dimensionless parameters of the Standard Model and GR, verify that none follows from G, hbar, c dimensional analysis, and map which kinds of new structure could generate each parameter.

## Current Research State
- Completed cycles before this task: 13; planning for cycle 15.
- Current focus: Implement T-011: Dimensionless parameters of the Standard Model: inventory and structural origin.
- Last cycle: completed (task T-010).
- Verified claims in memory: 24; failed approaches: 2.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- alpha = e^2/(4 pi eps_0 hbar c) = 7.2973525643(11)e-3
- m_e/m_p = 1/1836.152673426(32)
- alpha_s(M_Z), sin^2 theta_W, CKM/PMNS mixing angles and phases, theta_QCD, Lambda/(some scale)^4

## Known Results
- C-CONST-1 [REFUTED]: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c (task T-002, cycle 2)
- C-CONST-2 [FORMALLY_VERIFIED]: The only dimensionless product of G, hbar and c is 1 (task T-002, cycle 2)
- C-CONST-3 [NUMERICALLY_SUPPORTED]: The CODATA value of alpha is not 1 (task T-002, cycle 2)

## Failed Approaches
- F-001 [REFUTED] Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
- F-002 [REFUTED] Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets: Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Concrete Next Steps
- Retrieve and record CODATA/PDG values with sources
- Classify each parameter by type (gauge coupling, mass ratio, mixing angle, phase, cosmological term)
- For each class list candidate deeper origins (compactification moduli, fixed points, landscape statistics, anthropic selection) as hypotheses
- Do not present candidate origins as established results

## Affected Files
- datasets/sm_parameters.json
- research/sm_parameters.md
- hypotheses/registry.json

## Expected Scientific Results
- A sourced inventory document
- REFUTED remains for deriving these numbers from G, hbar, c alone
- HYPOTHESIS entries for candidate deeper origins

## Mandatory Verification Methods
- Source check against Particle Data Group / CODATA; record retrieval date and exact table
- Dimensional analysis showing each parameter is dimensionless and independent of G, hbar, c
- Critic audit: no fabricated values, no claim that the list is derived from first principles

## Abort Criteria
- A value cannot be traced to a checked public source; omit it instead of guessing
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=4, max_llm_tokens=1500; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Every value has a source URL and retrieval date
- Status is HYPOTHESIS unless a derivation is actually proved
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
