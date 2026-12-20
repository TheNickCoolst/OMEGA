# Research program

The founding research program lives in [`config/research_program.json`](../config/research_program.json).
It defines fourteen tasks:

- **T-001 .. T-013** - implemented and executed in `experiments/` with cycle
  reports in `reports/`.
- **T-014** - proposed follow-up task (subsystem-resolved entropies and scrambling
  diagnostics in random-unitary evaporation). The Director + Archivist write its
  complete implementation prompt in `prompts/generated/`; a later agent session
  implements and runs it.

See [`sm_parameters.md`](sm_parameters.md) for the T-011 sourced inventory of
dimensionless Standard Model and cosmological parameters.

Cycle reports are written to `reports/cycle-NNNN.md`. Verified claims are stored
in `memory/verified_results.json`, hypotheses in `hypotheses/registry.json`,
refuted approaches in `memory/failed_approaches.json` and `failures/`, and
theory notes in `theories/`.

Nothing in this directory is a claim. Claims live in memory and reports with an
explicit status.
