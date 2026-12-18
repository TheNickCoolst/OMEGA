# FREEPATH POLICY - zero cost and secure automation

## 1. Budget rule

The permanent operating budget is **0.00 EUR**. Every component must work
inside free tiers and open-source licences. No component may depend on a paid
Claude plan or any paid API.

Allowed:

- Public GitHub repository, standard free GitHub-hosted runners
  (`ubuntu-latest`), GitHub Pages, GitHub Actions artifacts with short
  retention.
- Open-source Python packages from PyPI: SymPy, NumPy, SciPy, mpmath,
  z3-solver, PyYAML, pytest.
- Lean 4 via the free `elan` installer.
- Quantized open-weight GGUF models with a checked licence, run locally with
  `llama.cpp` on CPU, or via a local `llama-server` endpoint on `127.0.0.1`.

Forbidden:

- Paid model APIs, paid servers, paid GPU instances, larger paid runners,
  automatic subscriptions, paid storage.
- Pre-trained-model use that violates a licence or acceptable-use term.
- Using GitHub Actions as a general-purpose free compute service. Jobs are
  short, bounded, project-specific and rate-limited.
- Uncontrolled recursive workflow chains, artificial activity commits.
- Sending repository secrets or private data to any model endpoint.

## 2. Model policy

- The deterministic mathematical engine is the primary research path and must
  work with no model installed.
- The local model adapter (`models/runtime.py`) accepts only a local
  `llama.cpp` OpenAI-compatible server. Non-local URLs are rejected unless
  explicitly allowed in trusted config (default: not allowed).
- Candidate models are listed in `models/registry.json` with licence, source
  URL, file size, SHA-256 where tested, measured memory and measured speed.
- Licence, file size and suitability are checked before use. Measured numbers
  come from `benchmarks/` and are labelled with hardware and thread count.
- A model output is never evidence for a mathematical claim. Model text may
  only draft or rephrase; the Verification engine and Critic decide status.

## 3. GitHub Actions resource limits

- `research-cycle.yml`: hourly schedule at minute 17, one concurrency group
  (`omega-research-cycle`, `cancel-in-progress: false`), job timeout 25 min,
  code budget of at most 12 cycles per day, 15 min of compute per cycle.
- `verification.yml`: on push to main, on pull requests, manual. Read-only.
- `formal-proofs.yml`: on proof-related changes, weekly, manual. Read-only.
- `simulation.yml`: weekly, manual. Read-only.
- `auto-merge.yml`: triggered by `workflow_run` of `research-cycle`.
- `recovery.yml`: every 3 hours, manual. Dispatches at most one research cycle
  when the loop is stalled and no run or research PR is active.
- `dashboard.yml`: on `workflow_run` of success workflows, daily, manual.
  Deploys GitHub Pages.

No workflow uses `pull_request_target`, `write-all`, or `${{ secrets.* }}`.
No workflow uses cron more often than hourly. Artifacts are retained for at most
3 days.

## 4. Security model

- **Research job**: `permissions: contents: read`, `persist-credentials: false`,
  no secrets, deterministic backend. It computes and creates an artifact.
- **Publish job**: `contents: write`, `pull-requests: write`. It checks out
  trusted `main`, downloads the artifact, validates every member path against
  the allowlist in `config/omega.json` (regular files only, size limits),
  copies data files only, commits to a `research/cycle-NNNN` branch and opens a
  PR. It never executes artifact content.
- **Auto-merge verify job**: `contents: read`, `persist-credentials: false`.
  Checks the PR is from the same repository, targets `main`, uses the research
  branch prefix, contains only allowlisted data paths, and verifies the exact
  PR head SHA by running the trusted verification sweep.
- **Auto-merge merge job**: `contents: write`, `pull-requests: write`, no
  checkout of PR code. It confirms the head SHA still equals the verified SHA
  and merges. After merge it dispatches verification and dashboard workflows.
- **Workflow note**: events created with the default `GITHUB_TOKEN` do not
  start other `push`/`pull_request` workflows. `workflow_run` and
  `workflow_dispatch` do start. The design uses `workflow_run` plus explicit
  dispatches, so no long-lived PAT or GitHub App is required.
- **Recovery job**: `contents: read`, `actions: write`. Trusted script only. It
  never checks out PR content. It skips if a run is in progress, if an open
  research PR exists, or if the budget is exhausted.
- **Dashboard job**: `contents: read`, `pages: write`, `id-token: write`.
  Trusted script builds static HTML from memory data with HTML escaping. It
  does not execute research output.
- **Branch protection**: if `main` is protected, the bot needs permission to
  merge or the rules must allow the verified auto-merge workflow. This is a
  repository setting outside the code; see `reports/setup-notes.md`.

## 5. One-time settings outside the repository

1. **Settings -> Pages -> Build and deployment -> Source: GitHub Actions**
   (needed for `dashboard.yml`; without it `actions/configure-pages` fails).
2. **Settings -> Actions -> General -> Workflow permissions -> Allow GitHub
   Actions to create and approve pull requests** (needed for `gh pr create`
   with `GITHUB_TOKEN` in the publish job). The default workflow permission can
   stay at "Read repository contents and packages permissions"; each workflow
   declares the permissions it needs.
3. If branch protection is enabled on `main`, allow the auto-merge job to merge
   after verification (or keep `main` unprotected for the bot's verified PRs).

Observed on the initial push of commit `7e061ab`: `verification.yml` and
`formal-proofs.yml` ran green on GitHub; `dashboard.yml` failed at
`actions/configure-pages` because Pages was not enabled; `research-cycle.yml`
was not triggered from the founding environment because `workflow_dispatch`
needs an authenticated token. Exact manual steps: `reports/setup-notes.md`.

## 6. Incident rule

If an experiment fails, if a workflow is interrupted, or if a model is
unavailable, the system falls back to deterministic computation and records
the event. It never replaces a failed check with a passing placeholder.
