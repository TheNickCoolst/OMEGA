# PROJECT OMEGA

An autonomous, zero-cost research system for fundamental mathematical physics.
OMEGA builds a verified knowledge base from the bottom up: it derives symbolic
results, re-checks them with independent methods, tries to refute them, stores
the outcome, and writes the next research task.

**The mission is long-term scientific progress, not software.** The software is
the laboratory. Every claim in the repository carries one of seven explicit
epistemic statuses. Nothing is called a discovery without proof.

## Current status

- Infrastructure: bootstrapped (mathematics engine, verification engine,
  ten-role deterministic agent system, persistent memory, FreePath model
  runtime, seven GitHub Actions workflows, public dashboard).
- Research: T-001..T-019 executed and verified (42 claims: 13
  FORMALLY_VERIFIED, 27 NUMERICALLY_SUPPORTED, 2 REFUTED; five planning cycles).
  T-008 (spectral dimension of 2D causal sets) is a negative result: simple
  graph-Laplacian walks show no stable d_s = 2 plateau and are recorded in
  [failures/](failures/). T-009 (entanglement first law in a finite-dimensional
  toy model) supports the first law numerically and verifies the remainder
  identity symbolically; it makes no gravity or holography claim. T-010
  (envariance and the Born rule) verifies the equal-amplitude swap criterion
  symbolically and derives rational Born weights only conditionally on two
  explicit probability postulates; the physical Born-rule claim remains
  HYPOTHESIS H-012. T-011 (dimensionless Standard Model and cosmological
  parameters) provides a sourced CODATA 2022 / PDG 2026 inventory
  ([research/sm_parameters.md](research/sm_parameters.md)); its exact
  dimensional check confirms that none of the listed parameters follows from
  G, hbar and c alone (C-SM-1, H-002 remains REFUTED), while provenance and
  internal consistency are checked numerically (C-SM-2). Candidate deeper
  origins remain HYPOTHESIS H-013..H-016. T-012 (toy Page curve from random-unitary
  black-hole evaporation) simulates N=64 with 24 fixed seeds: the mean radiation
  entanglement entropy rises from 0 to 1.5874 +- 0.0104 at k=3, where the remaining
  black-hole and radiation dimensions both equal 8, then falls to 2.9e-15 at complete
  evaporation; unitarity and global purity hold to 1e-15 (C-PAGE-1 and C-PAGE-2,
  NUMERICALLY_SUPPORTED). The result is a toy-model statement only: H-017 is the
  toy-model hypothesis, while physical relevance H-018 and H-008 remain HYPOTHESIS;
  the model does not derive Hawking radiation or resolve the information paradox.
  T-013 (finite-size scaling and negative controls) extends the toy model to
  N=16,32,64,128 with 64 fixed seeds. The central entropy deficit agrees with the
  exact Haar Page-average deficit within a maximum absolute residual of 0.0177
  (maximum |z|=1.74), and the absolute residual decreases along even K
  (0.0177 -> 0.0036) and odd K (0.0121 -> 0.0041); every seed turns over at a
  central step, and a deterministic rerun matches exactly (C-PAGE-3,
  NUMERICALLY_SUPPORTED). For odd K the central entropy is the average of the two
  central steps. A deliberately non-unitary reset control at N=64 is monotone
  non-decreasing for all 64 seeds, ends with mean entropy 2.7822 +- 0.0254 and
  mean global purity 0.0865 (maximum purity error 0.9576), so it removes the
  turnover and fails purity recovery (C-PAGE-4, NUMERICALLY_SUPPORTED). No
  asymptotic exponent beyond N=128 and no physical Page-curve derivation are
  claimed. H-019 and H-020 are the new toy-model hypotheses; H-018 and H-008
  remain HYPOTHESIS. T-014 (subsystem-resolved entropies and scrambling
  diagnostics) finds positive subsystem mutual information and purity above
  maximally mixed in the unitary toy model, absent in the product/reset control
  (C-PAGE-5, C-PAGE-6, NUMERICALLY_SUPPORTED). T-015 (asymptotic Page-deficit
  scaling and alternative emission controls) extends the toy model to N=256,512
  (K=8,9) with matrix-free state propagation and full-basis Lanczos entropies:
  the central deficit still agrees with the exact Haar Page average (maximum
  |residual| 0.0033 at N=256,512; maximum |z| 0.75), the absolute residual
  decreases along even K=4,6,8 and odd K=5,7,9, and a fixed-partition unitary
  control keeps purity one but gives zero radiation entropy (C-PAGE-7,
  C-PAGE-8, NUMERICALLY_SUPPORTED). No asymptotic exponent beyond N=512 is
  claimed. T-016 (greybody-inspired partial-mixing emission control and
  tripartite information) shows that the seed-averaged central toy radiation
  entropy decreases monotonically as p_mix decreases over (1.0, 0.75, 0.5,
  0.25, 0.0) at K=6,8 (N=64,256) while every trajectory stays unitary and pure,
  with dense cross-checks at N=16..128 (C-PAGE-9, NUMERICALLY_SUPPORTED); for
  the pure toy state at K=6..9 (N=64..512) the pure-state identities
  S_AB=S_C, S_AC=S_B, S_BC=S_A and I3(A:B:C)=0 hold to numerical precision while
  seed-averaged I(A:B), I(A:C) and I(A:BC) are nonzero and cancel in I3
  (C-PAGE-10, NUMERICALLY_SUPPORTED). p_mix is a declared toy parameter, not a
  physical greybody factor; physical interpretation remains HYPOTHESIS.
  T-017 (larger-N greybody-inspired emission and four-party entropy
  diagnostics) extends the toy greybody control to N=1024,2048 (K=10,11) with
  matrix-free trajectories and dense cross-checks. The seed-averaged central
  entropy decreases strictly as p_mix decreases at every K=6,8,10,11, and at
  p_mix=1 all 64 seeds turn over and match the exact finite-size Haar Page
  average within the predeclared residual and z thresholds (C-PAGE-11,
  NUMERICALLY_SUPPORTED). Four-party checks for A|B|C|D at K=7..11 find
  nonzero seed-averaged SSA and mutual-information signals with no inequality
  violations; pure-state identities and dense cross-checks hold to numerical
  tolerance (C-PAGE-12, NUMERICALLY_SUPPORTED). p_mix remains a declared toy
  parameter, not a physical greybody factor; physical interpretation remains
  HYPOTHESIS. T-018 (four- and five-party toy entropy residuals under greybody
  partial mixing) finds strictly decreasing four-party SSA, pair-MI and |I3|
  residuals with p_mix at K=7..11 while all Shannon-type inequalities, purity
  and dense cross-checks hold (C-PAGE-13, NUMERICALLY_SUPPORTED), and positive
  seed-averaged five-party residuals for p_mix>0 with all tested identities
  satisfied (C-PAGE-14, NUMERICALLY_SUPPORTED). T-019 (conditional entropy and
  mutual information curves versus step k) measures contiguous radiation splits
  A|B at K=10,11 (N=1024,2048, 32 fixed seeds) across p_mix: all pure-state
  complement identities, conditional/mutual-information bounds, purity checks
  and dense cross-checks at N=16..128 hold, and at every (K,k) row the
  seed-averaged S(A), S(B), S(AB) and I(A:B) increase strictly with p_mix
  (C-PAGE-15 and C-PAGE-16, NUMERICALLY_SUPPORTED). At p_mix=1 the conditional
  entropy is positive at early steps and negative at late steps, while mutual
  information increases strictly with step k at both K. p_mix remains a
  declared toy parameter, not a physical greybody factor; physical
  interpretation remains HYPOTHESIS. T-020 (extended radiation partitions and
  larger K) is proposed with a complete implementation prompt in
  [prompts/generated/](prompts/generated/). See [reports/](reports/) and
  [memory/verified_results.json](memory/verified_results.json).
- FreePath model check: real CPU benchmarks were run with `llama.cpp` on
  quantized open-weight models (licences and numbers in
  [models/registry.json](models/registry.json)). The deterministic engine is
  the default path in CI. No paid service is used.

## Quick start

```bash
pip install -e ".[dev]"
python -m pytest                      # test suite
python scripts/verify_all.py          # verification sweep
python scripts/run_cycle.py           # one research cycle (uses memory/)
python scripts/build_dashboard.py     # rebuild dashboard/index.html
python scripts/check_workflows.py     # validate GitHub Actions files
```

Optional local model (free, CPU):

```bash
llama-server -m <model>.gguf --host 127.0.0.1 --port 8080 -t 4
OMEGA_LLM_BASE_URL=http://127.0.0.1:8080 python scripts/run_cycle.py
```

The runtime only accepts a local llama.cpp server. It never calls a paid API.

## How the loop works

```
memory/ (state, queue, failures, verified results, checkpoint)
   -> Director picks the next task
   -> Mathematics + Physics + Discovery agents formulate claims
   -> Simulation agent runs exact/numeric experiments
   -> Verification engine applies independent checks
   -> Critic tries to refute
   -> Archivist updates memory, theories, reports, next prompts
   -> scripts/package_artifacts.py -> publish job -> research branch + PR
   -> auto-merge verifies the PR head SHA -> merge to main
   -> dashboard builds and deploys to GitHub Pages
```

Scheduled GitHub Actions runs at most one research cycle per hour inside a
strict daily budget. `recovery.yml` restarts a stalled loop. `verification.yml`
re-runs the full verification sweep on main and on pull requests.

## Repository map

| Path | Purpose |
| --- | --- |
| `agents/` | Ten role agents + prompt generator (deterministic, optional local LLM) |
| `orchestrator/` | Cycle runner, memory store, budget accounting |
| `mathematics/` | Symbolic algebra, dimensional analysis, interval arithmetic, numerics |
| `verification/` | Status rules, independent checks, Z3 and Lean 4 bridges |
| `physics/` | Symbolic physics derivations |
| `simulations/` | Numerical experiments |
| `experiments/` | Task runners that produce claims and evidence |
| `models/` | FreePath model registry and local llama.cpp adapter |
| `memory/` | Persistent research state (JSON + next prompt) |
| `prompts/generated/` | Self-generated follow-up task prompts |
| `hypotheses/`, `theories/`, `proofs/` | Hypotheses, theory notes, formal proofs |
| `failures/`, `reports/`, `research/` | Refuted approaches, cycle reports, program |
| `benchmarks/` | Measured runtime benchmarks |
| `datasets/` | Sourced constants (CODATA 2022, IAU 2015) and dimensionless SM/GR parameter inventory (PDG 2026) |
| `dashboard/` | Static public dashboard (GitHub Pages) |
| `config/` | Budget, runtime and publication settings |
| `scripts/` | CLI entry points for cycles, verification, publishing, recovery |
| `.github/workflows/` | Seven runnable automation workflows |
| `tests/` | Test suite covering math, physics, agents, runtime, workflows |

## Governance documents

- [MASTER_PROMPT.md](MASTER_PROMPT.md) - permanent mission directive.
- [CLAUDE.md](CLAUDE.md) - binding work instructions for agent sessions.
- [RESEARCH_CONSTITUTION.md](RESEARCH_CONSTITUTION.md) - principles and scope.
- [SCIENTIFIC_STANDARDS.md](SCIENTIFIC_STANDARDS.md) - evidence and status rules.
- [FREEPATH_POLICY.md](FREEPATH_POLICY.md) - zero-cost and security rules.

## Public dashboard

The dashboard is built into `dashboard/` and deployed by `dashboard.yml` to
GitHub Pages: <https://thenickcoolst.github.io/OMEGA/>.

Repository settings (applied 2026-12-21):

1. **Pages**: Source **GitHub Actions** (enabled through the API).
2. **Actions**: **Allow GitHub Actions to create and approve pull requests**
   enabled; default workflow permissions stay read-only.
3. **Auto-merge**: allowed.

Autonomous PRs use two paths, both verified read-only on the exact PR head SHA
before a trusted job merges without checking out PR code:

- `research-cycle` publishes allowlisted research data to `research/cycle-NNNN`
  and opens a PR with a `Run-ID` marker.
- A same-repository PR labelled `automerge` is verified by `verification.yml`
  and then merged by `auto-merge.yml` after the full verification sweep passes.

See [reports/setup-notes.md](reports/setup-notes.md) for the exact status and
remaining blockers on GitHub.

## Honest limitations

- A passed symbolic or numeric check is not a physical theory. It is a
  mathematical consistency result under stated assumptions.
- `FORMALLY_VERIFIED` means machine-checked (Lean 4 / Z3) or exact symbolic
  derivation with independent exact or interval confirmation. It does not mean
  that the assumptions are true in nature.
- The first research cycle tests foundational bookkeeping and toy models. It
  does not derive quantum gravity, does not explain the numerical values of
  constants, and does not produce new empirical predictions.
- GitHub Actions workflows were validated locally (YAML schema, security rules,
  pytest). On the initial push to `main` (commit `7e061ab`), `verification` and
  `formal-proofs` ran green on GitHub; `dashboard` failed at
  `actions/configure-pages` because GitHub Pages is not enabled yet. The
  `research-cycle`, `auto-merge` and `recovery` workflows have not been executed
  on GitHub from the founding environment (no token for `workflow_dispatch`).
  Enable the two settings above and trigger `research-cycle` once manually.
- The scheduled loop is deterministic: it executes registered experiments and
  writes prompts, but it cannot write new experiment code by itself. When no
  executable pending task remains it becomes idle (no commits, no PRs) until an
  agent session implements the next generated prompt (currently T-020).
