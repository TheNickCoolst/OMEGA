# F-002 - Simple graph-Laplacian walks recover d_s = 2 on 2D causal sets

- Status: **REFUTED**
- Task: T-008
- Claim: C-CAUSAL-2
- Cycle: 9
- Recorded: 2026-12-18T15:50:42+00:00

## What was tried

Defined spectral dimension from normalised Laplacians of the comparability graph and Hasse cover graph of 2D Minkowski Poisson sprinklings and scanned N=150..1500 (dense) and N=2400 (Lanczos).

## Why it failed or was refuted

Neither walk has a stable plateau with d_s in [1.8, 2.2]: the longest span is a factor 1.21 in sigma, peaks grow with N (5.74->9.43 comp, 3.98->6.33 Hasse), and shuffled-time and Erdos-Renyi controls reproduce the same non-plateau curves. Simple graph-Laplacian walks are dominated by generic finite-graph behaviour.

## Consequence for future work

Do not repeat this approach without a genuinely new idea. Check `memory/failed_approaches.json` first.
