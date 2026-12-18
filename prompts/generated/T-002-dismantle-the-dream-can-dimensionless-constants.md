# OMEGA FOLLOW-UP TASK PROMPT - T-002: Dismantle the dream: can dimensionless constants come from G, hbar, c alone?

Generated: 2026-12-18 (UTC) | Target cycle: 2 | Prompt kind: executable | Repository: PROJECT OMEGA
Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.

## Task ID
T-002 (execution; priority 2; status pending)

## Scientific Goal
This task is executable with the current repository. Test hypothesis H-002: the fine-structure constant alpha is derivable from G, hbar, c alone. Prove or refute using exact dimensional algebra and CODATA alpha.

## Current Research State
- Completed cycles before this task: 0; planning for cycle 2.
- Current focus: Initial research program: execute T-001..T-006 and prepare T-007..T-012.
- Last cycle: n/a (task n/a).
- Verified claims in memory: 3; failed approaches: 0.
- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after.

## Relevant Equations
- G^a hbar^b c^d dimensionless implies a=b=d=0
- alpha = e^2 / (4 pi eps_0 hbar c), alpha^-1 = 137.035999177(21)
- dimension matrix det = 2, null space = {0}

## Known Results
- C-PLANCK-1 [FORMALLY_VERIFIED]: Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions (task T-001, cycle 1)
- C-PLANCK-2 [FORMALLY_VERIFIED]: Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c) (task T-001, cycle 1)
- C-PLANCK-3 [NUMERICALLY_SUPPORTED]: Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G (task T-001, cycle 1)

## Failed Approaches
- None recorded yet. Check memory/failed_approaches.json before repeating an approach.

## Concrete Next Steps
- Compute the dimension matrix determinant and null space exactly
- Run the Z3 homogeneous-system proof
- Check that the CODATA alpha interval excludes 1
- Write the negative result without overclaiming

## Affected Files
- experiments/exp_dimensionless.py
- physics/planck_units.py
- datasets/constants.json
- failures/

## Expected Scientific Results
- REFUTED: H-002 for dimensionless monomials in G, hbar, c
- FORMALLY_VERIFIED: only dimensionless monomial is 1
- Record F-001 failed approach

## Mandatory Verification Methods
- Exact determinant and null-space computation
- Z3 proof that no non-trivial dimensionless integer combination exists
- Interval arithmetic showing the CODATA alpha interval excludes 1
- Critic scope check: no-go only for functions of G, hbar, c alone

## Abort Criteria
- A non-trivial dimensionless monomial in G, hbar, c is found (would refute the theorem)
- CODATA source cannot be verified
- Runtime exceeds 300 seconds

## Resource Limits
- max_runtime_seconds=300, max_llm_calls=2, max_llm_tokens=800; daily cap from config/omega.json (max_cycles_per_day=12).
- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.

## Commit Requirements
- Refutation is documented in failures/ and memory/failed_approaches.json
- Scope note states which deeper theories are not excluded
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
