# Datasets

`constants.json` holds the physical constants used by the deterministic research
program. Each entry records its value, uncertainty, unit, exactness flag and
source. Values come from CODATA 2022 (NIST SP 959, published May 2024) and the
IAU 2015 Resolution B3 nominal solar mass parameter. The retrieval date is
2026-12-18.

Rules:

- Never edit a constant without updating its source and retrieval date.
- Never fabricate a measurement or a literature value.
- A computed number is not empirical support for a theory. It is a consistency
  check against published values.
- The file is read-only input for research code.
