# Research program

The founding research program lives in [`config/research_program.json`](../config/research_program.json).
It defines twelve tasks:

- **T-001 .. T-006** - executable experiments implemented in `experiments/`.
- **T-007 .. T-012** - proposed follow-up tasks. The Director + Archivist write
  complete implementation prompts for them in `prompts/generated/` during a
  planning cycle; a later agent session implements and runs them.

Cycle reports are written to `reports/cycle-NNNN.md`. Verified claims are stored
in `memory/verified_results.json`, hypotheses in `hypotheses/registry.json`,
refuted approaches in `memory/failed_approaches.json` and `failures/`, and
theory notes in `theories/`.

Nothing in this directory is a claim. Claims live in memory and reports with an
explicit status.
