# T-018 specification: greybody-inspired four-party residuals and five-party Shannon checks

- Task: **T-018** (priority 18, status `proposed` after PR #3)
- Target cycle: 22
- Depends on: T-017 / PR #3 (`C-PAGE-11`, `C-PAGE-12`, `H-028`, `H-029`)
- Hypothesis seed: **H-030** (toy model only; physical interpretation stays `HYPOTHESIS`)
- Suggested new claims: **C-PAGE-13** (four-party residuals versus `p_mix`) and
  **C-PAGE-14** (five-party Shannon-type checks) - confirm IDs against
  `memory/verified_results.json` before execution.

This is an implementation contract, not a result. Nothing in this file is a
claim. All statements are finite-dimensional toy-model statements. `p_mix` is a
declared toy parameter, not a physical greybody factor.

## 1. Scientific goal

Extend the T-017 four-party entropy diagnostics (`A|B|C` radiation blocks plus
remaining black hole `D`) from the pure Haar ensemble to the T-016
greybody-inspired partial-mixing ensemble across `p_mix` at `K=7..11`
(`N=128..2048`). Measure how seed-averaged four-party inequality residuals,
pair mutual informations and the tripartite information depend on `p_mix`.
In addition, test five-party Shannon-type entropy inequalities for a split of
toy radiation plus remaining black hole with fixed seeds, dense cross-checks at
small `N` and matrix-free/fast-first-step propagation at large `N`.

## 2. Fixed parameters

- Model: `d=2`, `N=2**K`, pure global state from random-unitary emission.
- Seeds: reuse `SCALING_SEEDS = tuple(20261220 + i for i in range(64))`.
- `p_mix` grid: `(1.0, 0.75, 0.5, 0.25, 0.0)` (same as T-016/T-017).
- Four-party sizes: `K in (7, 8, 9, 10, 11)`, even steps `k=6..K-2`.
- Five-party sizes: `K in (7, 8, 9, 10, 11)`, even steps `k=6..K-2`
  (requires `k >= 4`; four nonempty radiation blocks plus `D`).
- Dense cross-check seeds: `SCALING_SEEDS[:8]`; small `N` (`K=5,6,7`) and
  steps used by the T-017 four-party cross-check, plus matching five-party
  dense rows at `k=4,6` where four radiation blocks fit.
- Runtime limit: 600 s for the new T-018 experiment checks.

## 3. Definitions and required checks

### 3.1 Four-party residuals under partial mixing

At even step `k`, split emitted radiation into three nonempty contiguous blocks
`A|B|C` with sizes `a=floor(k/3)`, `b=floor((k-a)/2)`, `c=k-a-b`, and let
`D=B_k` (dimension `2**(K-k)`) be the remaining black hole. Every trajectory
uses unitary controlled kernels (Haar on `B_{k-1}` with probability `p_mix`,
otherwise `D_k (x) I_{E_k}`). For each seed and row compute:

- all 12 strong-subadditivity / weak-monotonicity residuals
  `S_XY + S_YZ - S_Y - S_XYZ` from pure-state complements;
- pair subadditivity and Araki-Lieb violations;
- pair complement identities `S_AB=S_CD`, `S_AC=S_BD`, `S_AD=S_BC`;
- reduced trace, hermiticity and state-norm errors;
- pairwise Lanczos versus dense entropy agreement on the overlapping rows;
- `I(A:BC) - I(A:B) - I(A:C) = -I3(A:B:C)` identity.

Acceptance for toy validity: all identity/positivity violations within the
predeclared tolerance (`1e-10`, dense/cross-check `1e-10`). Report seed-averaged
residuals, pair mutual informations and `I3` as functions of `p_mix` at fixed
`N`. A `p_mix` dependence counts only if the seed-averaged effect is stable
across seeds and `N` and reports standard errors; otherwise record a negative
result in `failures/` and `memory/failed_approaches.json`.

### 3.2 Five-party Shannon-type checks

At even step `k` (`k >= 4`), split the emitted radiation into four nonempty
contiguous blocks `A|B|C|E` using sizes
`a=floor(k/4)`, `b=floor((k-a)/3)`, `c=floor((k-a-b)/2)`, `e=k-a-b-c`, and let
`D=B_k` be the remaining black hole. Parties are `A, B, C, E, D`. For every
tested union of parties compute entropies from the pure global state (using
exact complement identities `S(X)=S(X^c)` where useful). Check at least:

- subadditivity `S_X + S_Y >= S_XY` for disjoint nonempty `X,Y`;
- strong subadditivity / weak monotonicity
  `S_XY + S_YZ >= S_Y + S_XYZ` for disjoint nonempty `X,Y,Z`;
- Araki-Lieb `S_XY + S_Y >= S_X` (equivalently via complements);
- conditional mutual informations and the five-party Shannon identity/
  inequality set defined by the subset table in the implementation.

Report the minimum residual, maximum violation, seed-averaged residual and
standard error per `(K, k, p_mix)` row. Dense reduced-matrix cross-check is
mandatory at small `N`; exact pure-state identities are checked at larger `N`.
A nonzero seed-averaged residual may be claimed only with standard errors and
must not be interpreted physically.

## 4. Required implementation shape

- `simulations/page_curve.py`:
  - greybody-inspired four-party simulation/analysis/cross-check functions
    using `fast_first_step=True` for `K >= 10`;
  - five-party simulation/analysis/cross-check functions using the same RNG
    stream and matrix-free/fast-first-step propagation at large `N`;
  - `run_greybody_four_five_party_checks(...)` returning numeric and critic
    checks plus analysis summary and metrics.
- `experiments/exp_page_curve.py`: runner
  `run_greybody_four_five_party(task, ctx)` producing C-PAGE-13/C-PAGE-14
  claim dicts and `failed_approaches`/`next_ideas`.
- `experiments/registry.py`: register the runner under a new unique key
  (proposed: `page_curve_greybody_four_five_party`).
- `tests/test_page_curve.py`: focused small-ensemble tests for fast-first-step,
  dense cross-checks, five-party identities, claim evaluation, and registry
  registration. Keep existing tests passing unchanged.

## 5. Mandatory cross-platform hash hygiene

The Linux reproducibility sweep compares claim hashes against fresh runs.
Before PR #3 the following failure classes were observed and must stay avoided
in T-018:

1. **No raw full-precision floats in `detail` strings.** Format every number
   (for example `:.4f`, `:.2f`, `:.1%`). Never interpolate Python lists/dicts of
   raw floats such as `f"{even_abs_residuals}"`.
2. **No hash-visible integer histograms counted from argmax on tied plateaus.**
   If peaks can tie between adjacent central steps, either collapse tied peaks
   into one central-peak class before counting or omit the raw per-step integer
   histogram from claim evidence data.
3. **No `None` versus float branches driven by near-zero noise.** If a mean or
   standard error can be numerical noise, apply an explicit tolerance
   (`abs(x) <= 1e-12 -> 0.0` / `None`) before serialising it into evidence.
4. **No convergence-count integers (Krylov dimension/steps) in claim evidence
   unless they are shown platform-invariant.** Prefer tolerances and float
   quantities that `stable_for_hash` can canonicalise to 6 significant digits.
5. Every new claim must pass a Linux verification rerun with an identical
   reproducibility hash; local pytest alone is not sufficient.

## 6. Required evidence checks

- deterministic rerun with identical seeds and parameters;
- dense versus matrix-free/Lanczos entropy cross-check on overlapping small
  `N` (`K=5,6,7`) for both four-party and five-party rows;
- exact purity-based identities and inequality sign checks at large `N`;
- standard errors over 64 seeds, finite and non-negative;
- critic checks for toy-model scope, `p_mix` status, absence of any physical
  greybody/Hawking/quantum-gravity/information-paradox claim;
- cancellation/abort criteria from the T-018 prompt: unstable `p_mix`
  dependence, runtime over 600 s, or any unscoped physical interpretation.

## 7. Workflow and edge-case test contract

These tests live on `research/t-018-prep` and must pass both on `main` and after
PR #3 is merged:

- `verification.yml` runs read-only on pull requests opened, synchronised,
  reopened, labelled or marked ready for review; adding/removing the
  `automerge` label therefore re-triggers verification.
- `auto-merge.yml` triggers on `research-cycle` and `verification` workflow
  runs, only accepts same-repository PRs, checks out the exact PR head SHA only
  in the read-only verify job, passes the validated `--mode` to the trusted
  merge script, and never checks out PR code in the write job.
- `validate_automerge_pr` rejects missing label, missing/mismatched verified
  head SHA, fork PRs, wrong base, closed PRs, `main` as head branch and empty
  file lists; it accepts label as a string or object.
- `merge_pr(..., mode="automerge")` accepts labelled same-repository code PRs
  only in dry-run and refuses unlabelled or SHA-mismatched PRs without invoking
  `gh pr merge`.
- Reproducibility hash tests pin the rules from section 5: nested 1e-15 float
  noise and negative zero are canonicalised; integer counts, raw detail strings
  and meaningful value changes are not hidden.

## 8. Definition of done

- T-018 experiment registered and executable via `scripts/run_cycle.py
  --task-id T-018` after PR #3 is merged.
- All new tests and the full existing suite pass on Linux and macOS.
- `verify_all.py --skip-lean` passes with matching stored hashes for all claims.
- Report records actual numbers, standard errors, scope and negative results;
  no physical claim is made; next prompt is generated by the Archivist.
