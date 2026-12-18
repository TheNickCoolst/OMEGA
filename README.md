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
- Research: first program executed. See [reports/](reports/) and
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
| `datasets/` | Sourced constants (CODATA 2022, IAU 2015) |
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

One-time repository setting: **Settings -> Pages -> Build and deployment ->
Source: GitHub Actions**. Without this setting the build still succeeds, but
the deploy job stops with an error.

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
  pytest). Actual runner execution must be checked in the Actions tab after the
  first push; this environment has no Actions API token.
