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

## Repository settings applied (2026-12-21)

Applied through the repository API with the owner token:

1. **GitHub Pages**: enabled with `build_type: workflow`;
   expected URL <https://thenickcoolst.github.io/OMEGA/>.
2. **Allow GitHub Actions to create pull requests**:
   `can_approve_pull_request_reviews: true`; default workflow permissions remain
   `read` and every workflow declares its own `permissions:` block.
3. **Allow auto-merge**: `allow_auto_merge: true`.

## Required steps (repository owner, once)

1. **First real research run**
   - Actions -> `research-cycle` -> Run workflow (`mode=auto`, `task_id` empty)
     once, or wait for the hourly schedule at minute 17.
   - Expected path: research job (read-only) -> artifact -> publish job
     (write, allowlist) -> PR on `research/cycle-NNNN` -> auto-merge find-pr
     (read-only) -> verify-pr (read-only, exact head SHA) -> merge job (write,
     no PR checkout, confirms head SHA) -> `main` -> dispatches `verification`
     and `dashboard`.
   - With the current queue the next automatic cycle is a planning/idle cycle
     until an executable pending task exists; that is expected and creates no
     commit.

## Labelled autonomous PRs

The `auto-merge` workflow also accepts same-repository PRs labelled
`automerge`. Path:

1. Create a PR with the `automerge` label (or add the label later; this triggers
   the `verification` workflow on the labeled event).
2. `verification` runs the read-only verification sweep on the PR head.
3. On workflow success, `auto-merge` validates the PR (same repository, base
   `main`, open, label present, head SHA matches the verified run), re-runs
   `verify_all.py --skip-lean` on the exact head SHA in a read-only job, then
   checks the head SHA again and merges from a trusted checkout that does not
   run PR code.
4. A failed verification is commented on the PR and nothing is merged.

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
- `verification` and `formal-proofs` were seen green on GitHub before the
  platform-dependent reproducibility hashes were changed; `dashboard` failed
  earlier because Pages was disabled and is now configured for GitHub Actions.
- `verification` currently fails on Linux for six legacy claims whose stored
  hashes were produced on another platform (C-ENT-1, C-ENT-2, C-PAGE-1..4).
  Those hashes are being repaired separately. Until that fix is on `main`, no
  PR can pass the Linux verification check and therefore none can auto-merge.
- The labelled-PR auto-merge path and the first real research PR still need a
  green end-to-end run on GitHub after the hash fix lands.
