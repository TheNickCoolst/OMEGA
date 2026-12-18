# Setup notes - one-time configuration outside the repository

The workflows, scripts and tests in this repository were validated locally
(YAML validation, security rules, pytest, Lean compilation). GitHub Actions
runs and GitHub Pages deployment require repository settings that cannot be
changed from a file commit. No GitHub API token was available in the founding
environment, so the following steps were **not** executed there and must be
checked once in the repository settings.

## Required steps

1. **GitHub Pages**
   - Settings -> Pages -> Build and deployment -> Source: **GitHub Actions**.
   - Without this, `dashboard.yml` builds successfully but the `deploy` job
     fails at `actions/deploy-pages`.
   - Expected URL: <https://thenickcoolst.github.io/OMEGA/>.

2. **Actions are enabled for the repository**
   - Settings -> Actions -> General -> Actions permissions: allow actions
     created by GitHub and reusable workflows (default for public repos).
   - Workflow permissions can stay at "Read repository contents and packages
     permissions"; every workflow declares its own `permissions:` block.

3. **First workflow runs (check in the Actions tab)**
   - `verification.yml` runs on push to `main` and on pull requests.
   - `research-cycle.yml` runs hourly at minute 17 and on manual dispatch
     (`mode=auto` or `mode=planning`).
   - `formal-proofs.yml` installs Lean 4 via `elan` and compiles
     `proofs/lean/Omega.lean`.
   - `simulation.yml` runs weekly and on manual dispatch.
   - `recovery.yml` runs every 3 hours and dispatches a research cycle when the
     loop is stalled.
   - `dashboard.yml` builds and deploys the static dashboard.

## Automatic main integration

The loop is:

```
research job (read-only) -> artifact -> publish job (write, allowlist) -> PR
  -> auto-merge find-pr (read-only) -> verify-pr (read-only, exact head SHA)
  -> merge job (write, no PR checkout, confirms head SHA) -> main
  -> dispatches verification.yml and dashboard.yml on main
```

`GITHUB_TOKEN`-created events do not trigger `push` or `pull_request`
workflows. This design therefore uses `workflow_run` (`auto-merge.yml` and
`dashboard.yml`) and explicit `gh workflow run` dispatches after the merge.
No long-lived PAT or GitHub App is required for the default setup.

### If `main` is protected

- Allow the bot (`github-actions[bot]`) to push merge commits to `main`, or
  add the auto-merge workflow as an allowed bypass.
- The merge job uses `gh pr merge --squash --delete-branch`; branch protection
  rules that require human review will block automatic merge. Either leave
  `main` unprotected for the bot's allowlisted data PRs, or configure the rule
  to require only the status checks from `verification` and
  `auto-merge / verify-pr`.

## Local model runtime (optional, free)

The deterministic backend is the CI default (`OMEGA_MODEL_MODE: deterministic`).
For local experimentation only:

```bash
llama-server -m <model>.gguf --host 127.0.0.1 --port 8080 -t 2 -c 1024
OMEGA_MODEL_MODE=auto OMEGA_LLM_BASE_URL=http://127.0.0.1:8080 \
  python scripts/run_cycle.py --task-id T-002
```

Only `127.0.0.1`/`localhost` endpoints are accepted; non-local URLs raise a
policy error. Model text is never evidence for a claim.

## Honest status of automation

- Workflows were checked with `python scripts/check_workflows.py` and tests.
- They were **not** executed on GitHub from the founding environment, because
  no GitHub token/API access was available there.
- Confirm the first runs in the Actions tab: `verification`, `formal-proofs`,
  `research-cycle` (Run workflow), and `dashboard` (after enabling Pages).
