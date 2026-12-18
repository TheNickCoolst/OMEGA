# SCIENTIFIC STANDARDS - evidence, status and reporting

## 1. Status definitions

Every claim in `memory/verified_results.json` and every hypothesis in
`hypotheses/registry.json` has exactly one status:

| Status | Meaning |
| --- | --- |
| `UNVERIFIED` | Stated, not yet checked, or checks incomplete/failed. |
| `HYPOTHESIS` | A proposed explanation or research direction; no verification claimed. |
| `CONJECTURE` | A precise mathematical or physical statement believed but not proved. |
| `NUMERICALLY_SUPPORTED` | Supported by numerical evidence with convergence/error control, without an exact proof of the general statement. |
| `FORMALLY_VERIFIED` | Proved by a formal method: Lean 4 (no `sorry`, no `axiom`), Z3/SMT (negation proved unsatisfiable), or exact symbolic computation in a computer algebra system confirmed by an independent exact-rational or interval-arithmetic check. Applies to the stated assumptions only. |
| `EMPIRICALLY_SUPPORTED` | Consistent with cited published measurements, with uncertainties considered. Never assigned from internal tests alone. |
| `REFUTED` | A counterexample exists, an exact check fails on the core statement, or the hypothesis is shown impossible under its stated assumptions. |

Status is not a score of importance. A `REFUTED` hypothesis can be highly
valuable.

## 2. What `FORMALLY_VERIFIED` does not mean

- It does not mean that the assumptions describe nature.
- It does not mean peer review or community acceptance.
- It does not mean that a numerical value was measured.
- A claim about a physical system proved within a model is a model theorem. The
  report must state the model and its idealisations.

## 3. Verification layers

Relevant checks are selected per claim from:

- **Algebraic consistency**: exact symbolic simplification (`SymPy`), zero
  residual with rational arithmetic.
- **Formal proof**: Lean 4 files in `proofs/lean/`; forbidden tokens `sorry`,
  `admit`, `axiom`, `unsafe`, `implemented_by`, `native_decide`.
- **SMT proof**: Z3 proves the negation unsatisfiable over integers/rationals.
- **Dimensional consistency**: exact rational exponents in a dimension vector
  space (M, L, T, I, Theta, N, J); rank and null-space checks.
- **Interval arithmetic**: rigorous enclosures with `mpmath.iv`; sign and
  containment checks.
- **Numerics**: `SciPy` integration with tolerances, `NumPy` linear algebra,
  convergence under refinement, seeded Monte Carlo with confidence intervals.
- **Limits and edge cases**: low/high density, large/small mass, symmetry
  limits, parameter signs.
- **Conservation laws and symmetries**: energy, current, unitarity, invariance.
- **Critic**: independent counterexample search, assumption audit, numerical
  stability, known literature limits.
- **Reproducibility**: deterministic seeds, exact tested dependency versions in
  `constraints.txt`, SHA-256 hash over claim statement, assumptions, scope,
  status and evidence (floating-point evidence values canonicalized to 6
  significant digits, with magnitudes below 1e-13 snapped to zero, so hashes
  agree across CPUs and library builds).
  `scripts/verify_all.py` re-runs every experiment and compares both status
  and reproducibility hash against memory.

## 4. Status rules (implemented in `verification/engine.py`)

1. A refutation check that passes (counterexample found) sets `REFUTED`.
2. An essential check that fails leaves the claim `UNVERIFIED`.
3. A passing Lean or Z3 proof, or exact symbolic + independent exact/interval
   confirmation, gives `FORMALLY_VERIFIED`.
4. Numeric evidence with at least two independent passing checks gives
   `NUMERICALLY_SUPPORTED`.
5. `HYPOTHESIS` and `CONJECTURE` are author-assigned and cannot be upgraded by
   the engine without evidence checks.

## 5. Reporting template

Every cycle report contains:

- cycle number, task ID, date, agent roles used, model backend (deterministic
  or local GGUF model name);
- objective and hypotheses;
- claims with statement, assumptions, scope, status, evidence list and
  reproducibility hash;
- Critic findings and known limitations;
- failed approaches (with reason);
- resource usage (runtime, LLM calls/tokens, budget);
- next task and link to generated prompt.

## 6. Numerical standards

- Floating-point values are reported with about 10 significant digits and a
  relative deviation where a reference exists.
- Convergence studies vary at least two resolutions or fit windows.
- Monte Carlo uses fixed seeds and reports standard error.
- Uncertainties of physical constants are propagated by interval arithmetic,
  not by ignoring them.

## 7. Literature and sources

- Cite only sources actually consulted. `datasets/constants.json` records the
  source URL and retrieval date for every constant.
- Do not cite a paper as support for a statement unless its content was
  checked. Where a derivation is standard textbook material, say so and give
  the standard name (for example Bekenstein-Hawking entropy, Smarr relation,
  Noether's theorem) without inventing bibliographic details.
- Model licence and benchmark claims in `models/registry.json` record the
  exact source URL, file size, SHA-256 and measured values from this
  environment.
