# Setup notes - one-time configuration outside the repository

The workflows, scripts and tests were validated locally (YAML validation,
security rules, pytest, Lean compilation). Some repository settings cannot be
changed by a file commit and require the repository owner.

## Observed on GitHub (initial push of `main` at `7e061ab`)

Checked through the public GitHub API from the founding environment:

| Workflow | Result on GitHub | Note |
| --- | --- | --- |
| `verification` | success | pytest + verification sweep on `main` |
| `formal-proofs` | success | Lean 4 toolchain installed and `Omega.lean` compiled |
| `dashboard` | failure | failed at `actions/configure-pages`: Pages is not enabled (`has_pages: false`) |
| `research-cycle` | not run | needs `workflow_dispatch` with a token, or the hourly schedule |
| `auto-merge` | not run | waits for a `research-cycle` run / open research PR |
| `recovery` | not run yet | every 3 hours, manual |
| `simulation` | not run yet | weekly, manual |

No research PR exists yet, so the publish -> PR -> verify -> auto-merge path
has only been tested with local simulations and unit tests, not on GitHub.

## Required steps (repository owner, once)

1. **GitHub Pages**
   - Settings -> Pages -> Build and deployment -> Source: **GitHub Actions**.
   - Without this, `dashboard.yml` fails at `actions/configure-pages`.
   - Expected URL: <https://thenickcoolst.github.io/OMEGA/>.

2. **Allow GitHub Actions to create pull requests**
   - Settings -> Actions -> General -> Workflow permissions ->
     enable **Allow GitHub Actions to create and approve pull requests**.
   - Without this, the publish job fails at `gh pr create` with `GITHUB_TOKEN`.
   - Default workflow permissions can stay read-only; every workflow declares
     its own `permissions:` block.

3. **Actions enabled for the repository**
   - Settings -> Actions -> General -> Actions permissions: allow actions
     created by GitHub and reusable workflows (default for public repos).

4. **First real research run**
   - Actions -> `research-cycle` -> Run workflow (`mode=auto`, `task_id` empty)
     once after steps 1 and 2, or wait for the hourly schedule at minute 17.
   - Expected path: research job (read-only) -> artifact -> publish job
     (write, allowlist) -> PR on `research/cycle-NNNN` -> auto-merge find-pr
     (read-only) -> verify-pr (read-only, exact head SHA) -> merge job (write,
     no PR checkout, confirms head SHA) -> `main` -> dispatches `verification`
     and `dashboard`.
   - With the current queue the next automatic cycle is a planning/idle cycle
     until T-010..T-012 are implemented; that is expected and creates no commit.

## Automatic main integration design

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

- Workflows pass local static validation and tests.
- `verification` and `formal-proofs` were seen green on GitHub; `dashboard`
  fails until Pages is enabled; the write path through a real research PR has
  not yet been observed on GitHub.
- Confirm the first real run in the Actions tab after enabling the settings.
