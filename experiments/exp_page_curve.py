"""T-012: Toy Page curve from random-unitary black-hole evaporation.

Runs the deterministic ensemble in simulations/page_curve.py, builds the
Page-curve claim, checks unitarity/purity/complement-entropy identities and
records hypotheses H-017 (toy model) and H-018 (physical relevance, remains
HYPOTHESIS). No claim is made that the toy model resolves the information
paradox or derives Hawking radiation.
"""
from __future__ import annotations

import time

from experiments.common import as_checks, make_claim
from simulations import page_curve as pc

TASK_ID = "T-012"


def run(task: dict, ctx: dict) -> dict:
    start = time.perf_counter()
    analysis = pc.run_analysis()
    numeric, critic, _ = pc.run_checks(analysis)
    by_name = {c.name: c for c in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c1 = [
        by_name["numeric_page_curve_turnover"],
        by_name["numeric_page_time_dimension_match"],
        by_name["numeric_seed_average_standard_error"],
        by_name["numeric_entropy_schmidt_bound"],
        by_name["critic_toy_model_scope"],
        by_name["critic_no_information_paradox_resolution"],
    ]
    checks_c2 = [
        by_name["numeric_unitarity"],
        by_name["numeric_global_purity"],
        by_name["numeric_complement_entropy_and_reduced_states"],
        by_name["critic_toy_model_scope"],
        by_name["critic_no_information_paradox_resolution"],
    ]

    mean_curve = analysis["mean_curve"]
    sem_curve = analysis["sem_curve"]
    curve_text = ", ".join(
        f"{m:.4f} +- {s:.4f}" for m, s in zip(mean_curve, sem_curve)
    )
    claims = [
        {
            "claim": make_claim(
                "C-PAGE-1",
                "Radiation entanglement entropy in the random-unitary toy model follows a Page-like turnover",
                f"In the finite-dimensional toy model with N={analysis['total_dim']}={analysis['d']}^{analysis['n_qubits']} "
                f"and {analysis['n_seeds']} fixed seeds, the radiation entanglement entropy S_R(k) averaged over seeds "
                f"rises from 0 at k=0 to a maximum of {analysis['peak_mean_entropy']:.4f} +- {analysis['peak_sem']:.4f} "
                f"at k={analysis['peak_index_mean']} and falls to {analysis['final_mean_entropy']:.2e} at complete "
                f"evaporation k={analysis['n_qubits']}. The mean curve for k=0..{analysis['n_qubits']} is "
                f"[{curve_text}]. Every one of the {analysis['n_seeds']} seeds has its maximum at k={analysis['page_k']} "
                f"and turns over, rising monotonically before and falling monotonically after the peak. At the Page "
                f"time k={analysis['page_k']} the remaining black-hole dimension equals the radiation dimension, "
                f"{analysis['page_dim_b']}={analysis['page_dim_r']}=sqrt(N), at emitted fraction "
                f"{analysis['page_emitted_fraction']:.1f}. Each curve obeys the Schmidt bound "
                f"0 <= S_R(k) <= min(k,K-k) ln {analysis['d']} with maximum violation "
                f"{analysis['max_schmidt_bound_violation']:.2e}. This is a NUMERICALLY_SUPPORTED toy-model result only.",
                assumptions=[
                    "Finite-dimensional toy Hilbert space: N=64=2^6; black hole B_0 has dimension N and starts in the pure state |0...0>, radiation starts empty (a pure product spectator register of dimension N would not change any entropy)",
                    "At step k=1..6 the current black-hole factor is split as B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{6-k}; an independent Haar-random unitary U_k acts on B_{k-1}; E_k is appended to the radiation and B_k is traced out to form rho_R(k)",
                    "Haar unitaries are generated from the QR decomposition of complex Ginibre matrices with diagonal phase removal; fixed seeds are 20261220..20261243 (24 seeds)",
                    "Von Neumann entropies use exact dense diagonalization of the reduced density matrices (Schmidt spectra) for N<=64; no Lanczos approximation is needed at this dimension",
                    "Mean and standard error are computed over the 24 fixed seeds with sample standard deviation and ddof=1",
                ],
                scope=(
                    "Numerical statement for one finite-dimensional random-unitary toy model at N=64, K=6 qubits "
                    "and 24 fixed seeds. It shows that unitary Haar-random emission with a shrinking black-hole "
                    "factor yields a Page-like entropy turnover and recovery to zero. It does not model a physical "
                    "black hole, metric, horizon, Hawking temperature, greybody factors or semiclassical radiation, "
                    "does not derive the Page curve from quantum gravity, and does not resolve the black-hole "
                    "information paradox. H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-017",
            ),
            "checks": as_checks(checks_c1),
        },
        {
            "claim": make_claim(
                "C-PAGE-2",
                "The global toy evolution remains unitary and pure, and radiation and black-hole entropies agree at every step",
                f"Across {analysis['n_seeds']} seeds and {analysis['n_qubits']} emission steps "
                f"({analysis['n_seeds'] * analysis['n_qubits']} random unitaries), the maximum deviation "
                f"||U_k^dag U_k - I||_max is {analysis['max_unitarity_error']:.2e} and the global operator "
                f"G_k=U_k (x) I_R deviates from unitarity by at most {analysis['max_global_unitarity_error']:.2e}. "
                f"The pure global state keeps norm error <= {analysis['max_norm_error']:.2e}, total density-matrix "
                f"trace error <= {analysis['max_total_trace_error']:.2e}, and purity error "
                f"|Tr(rho_tot^2)-1| <= {analysis['max_purity_error']:.2e}, well below the 1e-10 abort threshold. "
                f"The reduced states rho_R and rho_B are Hermitian (max residual {analysis['max_hermiticity_error']:.2e}), "
                f"trace-normalized (max error {analysis['max_reduced_trace_error']:.2e}), positive within tolerance "
                f"(minimum eigenvalue {analysis['min_eigenvalue']:.2e}), and satisfy |S_R(k)-S_B(k)| <= "
                f"{analysis['max_entropy_complement_error']:.2e} at every step, as required for a pure bipartite state.",
                assumptions=[
                    "Same finite-dimensional random-unitary toy model, fixed seeds and Haar ensemble as C-PAGE-1",
                    "Double-precision dense linear algebra: QR Haar unitaries, explicit global operators G_k=U_k (x) I_R, outer-product total density matrix rho_tot=|psi><psi|, and symmetric reduced density matrices",
                    "Predeclared tolerances: unitary error <= 1e-12, state norm and trace error <= 1e-12, global purity error <= 1e-10, entropy complement identity <= 1e-10",
                ],
                scope=(
                    "Numerical verification of unitarity, norm preservation, global purity and the Schmidt "
                    "complement identity in the finite-dimensional toy Hilbert space only. It is not a proof "
                    "of unitarity of physical black-hole evaporation, not a continuum or quantum-gravity result, "
                    "and not evidence that the information paradox is resolved."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-017",
            ),
            "checks": as_checks(checks_c2),
        },
    ]

    curve_rows = "\n".join(
        f"| {row['k']} | {row['emitted_fraction']:.3f} | {row['dim_black_hole']} | "
        f"{row['dim_radiation']} | {row['entropy_mean']:.4f} +- {row['entropy_sem']:.4f} | "
        f"{row['ideal_bound']:.4f} |"
        for row in analysis["curve_summary"]
    )
    check_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in numeric + critic
    )
    theory_md = f"""# T-012 - Toy Page curve from random-unitary black-hole evaporation

**Result:** In the finite-dimensional random-unitary toy model with
N = {analysis['total_dim']} = {analysis['d']}^{analysis['n_qubits']} and {analysis['n_seeds']} fixed seeds, the mean
radiation entanglement entropy rises from 0 to a peak of
{analysis['peak_mean_entropy']:.4f} +- {analysis['peak_sem']:.4f} at k={analysis['peak_index_mean']},
where dim B_k = dim R_k = {analysis['page_dim_b']}, and falls to
{analysis['final_mean_entropy']:.2e} at complete evaporation (C-PAGE-1,
**NUMERICALLY_SUPPORTED**). Every seed turns over at k={analysis['page_k']}.
Global unitarity, purity and the complement-entropy identity hold to
double-precision accuracy (C-PAGE-2, **NUMERICALLY_SUPPORTED**).

**This is a toy model only.** It does not resolve the black-hole information
paradox, does not model semiclassical Hawking radiation, and makes no
quantum-gravity claim. The toy-model statement is hypothesis H-017; physical
relevance is H-018, which remains **HYPOTHESIS**. H-008 also remains
**HYPOTHESIS**.

## Model and equations

- Initial state: pure |0...0> on black hole B_0 with dimension
  N = {analysis['total_dim']}; radiation starts empty. At step k = 1..{analysis['n_qubits']},
  B_{{k-1}} = B_k (x) E_k with dim E_k = {analysis['d']} and
  dim B_k = {analysis['d']}^{{{analysis['n_qubits']}-k}}.
- At each step an independent Haar-random unitary U_k acts on B_{{k-1}},
  E_k joins the radiation, and B_k is traced out:
  rho_R(k) = Tr_{{B_k}} |psi_k><psi_k|, S_R(k) = -Tr rho_R(k) ln rho_R(k).
- The global state stays pure, so S_R(k) = S_{{B_k}}(k). At k = {analysis['n_qubits']}
  the black-hole factor has dimension 1 and S_R({analysis['n_qubits']}) = 0.
- Page time: S_R peaks when dim B_k ~ dim R_k, here at k = {analysis['page_k']}
  where dim B_k = dim R_k = sqrt(N) = {analysis['page_dim_b']}.
- Exact dense diagonalization of the Schmidt spectrum is used; N <= 64 is
  small enough that no Lanczos approximation is required.

**Note on initial radiation dimension:** the task statement lists dim B =
dim R = N for the initial state. In the evaporating realization B_0 has
dimension N and radiation starts empty. A pure product spectator register of
dimension N would not change any reduced entropy; the Page equality
dim B_k = dim R_k = sqrt(N) = {analysis['page_dim_b']} occurs at k = {analysis['page_k']}.

## Ensemble mean curve

| k | emitted fraction | dim B_k | dim R_k | mean S_R(k) +- SEM | Schmidt bound min(k,K-k) ln d |
| --- | --- | --- | --- | --- | --- |
{curve_rows}

- Seeds: {analysis['seeds'][0]}..{analysis['seeds'][-1]} ({analysis['n_seeds']} fixed seeds).
- Peak: k = {analysis['peak_index_mean']}, mean {analysis['peak_mean_entropy']:.4f} +- {analysis['peak_sem']:.4f}
  (relative SEM {analysis['peak_relative_sem']:.2%}); Schmidt-bound deficit at the peak
  {analysis['peak_page_correction']:.4f}.
- Every seed has its maximum at k = {analysis['page_k']}, rises monotonically before the
  peak and falls monotonically after it; the final entropy is at most
  {analysis['max_final_entropy']:.2e}.
- Unitarity: max ||U_k^dag U_k - I|| = {analysis['max_unitarity_error']:.2e};
  max ||G_k^dag G_k - I|| = {analysis['max_global_unitarity_error']:.2e};
  max norm error = {analysis['max_norm_error']:.2e}.
- Purity: max |Tr(rho_tot^2) - 1| = {analysis['max_purity_error']:.2e};
  max total trace error = {analysis['max_total_trace_error']:.2e}.
- Reduced states: max |S_R - S_B| = {analysis['max_entropy_complement_error']:.2e};
  max reduced trace error = {analysis['max_reduced_trace_error']:.2e};
  minimum eigenvalue = {analysis['min_eigenvalue']:.2e}.

## Checks

{check_rows}

## What the toy model does and does not say

Does:

- It shows that unitary Haar-random interactions plus a shrinking black-hole
  factor produce a Page-like radiation entropy curve: entropy grows while the
  radiation Hilbert-space dimension is smaller than the remaining black-hole
  dimension, peaks when the dimensions are equal, then falls to zero at
  complete evaporation.
- It verifies numerically that global purity and unitarity are compatible with
  this turnover and with recovery of a pure radiation state at the end.
- It provides a reproducible, seed-averaged baseline for future finite-size
  scaling and negative-control studies.

Does not:

- It contains no geometry, metric, horizon, Hawking temperature, greybody
  factors or semiclassical field calculation. It is not a derivation of
  Hawking radiation or of the Page curve in general relativity.
- It does not prove that physical black-hole evaporation is unitary or that
  nature realizes Haar-random unitaries on black-hole Hilbert space.
- It does not resolve the black-hole information paradox; the Page turnover is
  a kinematic consequence of random unitaries and a pure global state in this
  finite-dimensional toy model.
- It makes no claim about quantum gravity or spacetime emergence. H-018
  (physical relevance) and H-008 (entanglement geometry) remain **HYPOTHESIS**.

## Scope and runtime

Toy quantum model only; no holographic, gravitational or semiclassical claim.
Runtime for this experiment: {runtime_s:.3f} s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-012",
            "title": "Toy Page curve from random-unitary black-hole evaporation",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-017",
                "title": "Random-unitary toy black-hole evaporation produces a Page-like radiation entropy curve",
                "statement": (
                    "In the tested finite-dimensional toy model with N=64=2^6, d=2, K=6 and 24 fixed seeds, "
                    "where a pure black-hole state emits six qubits through independent Haar-random unitaries "
                    "on the remaining black-hole factor, the seed-averaged radiation entanglement entropy "
                    "rises from 0, peaks at k=3 where dim B_k=dim R_k=8, and returns to zero at complete "
                    "evaporation, with global unitarity and purity preserved to numerical precision."
                ),
                "claim_id": "C-PAGE-1",
                "notes": (
                    "Proposed and numerically supported by T-012 only for N=64, K=6, d=2 and 24 fixed seeds "
                    "(C-PAGE-1 and C-PAGE-2). Finite-size scaling beyond N=64 is proposed as T-013 and is not "
                    "claimed. Toy-model statement only; no claim about physical black holes, semiclassical "
                    "Hawking radiation or resolving the information paradox."
                ),
            },
            {
                "id": "H-018",
                "title": "Page-like entanglement recovery is a qualitative feature of unitary black-hole evaporation",
                "statement": (
                    "If black-hole evaporation is described by unitary quantum evolution of a finite-dimensional "
                    "black hole into radiation, then the radiation entanglement entropy qualitatively follows a "
                    "Page-like turnover; the random-unitary toy model captures this kinematic pattern but not "
                    "the semiclassical geometry, greybody factors or a derivation of unitarity in quantum gravity."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-012 as HYPOTHESIS. The numerical toy-model result does not prove that "
                    "physical black-hole evaporation is unitary and does not resolve the information paradox. "
                    "No quantum-gravity construction is supplied; remains HYPOTHESIS."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Test finite-size scaling of the random-unitary Page curve and the peak entropy deficit for N=16,32,64,128 with fixed seeds and standard errors.",
            "Compare unitary random-unitary evaporation with a non-unitary or fixed-partition monotonic emission control to identify which assumptions produce the turnover.",
            "Study subsystem-resolved entropies and scrambling diagnostics in the toy model without claiming physical Hawking radiation.",
        ],
        "metrics": {
            "n_dim": analysis["total_dim"],
            "n_qubits": analysis["n_qubits"],
            "d_emit": analysis["d"],
            "n_seeds": analysis["n_seeds"],
            "mean_curve": analysis["mean_curve"],
            "sem_curve": analysis["sem_curve"],
            "peak_index_mean": analysis["peak_index_mean"],
            "page_k": analysis["page_k"],
            "page_dim_b": analysis["page_dim_b"],
            "page_dim_r": analysis["page_dim_r"],
            "peak_mean_entropy": analysis["peak_mean_entropy"],
            "peak_sem": analysis["peak_sem"],
            "final_mean_entropy": analysis["final_mean_entropy"],
            "all_turn_over": analysis["all_turn_over"],
            "all_peak_at_page_time": analysis["all_peak_at_page_time"],
            "max_unitarity_error": analysis["max_unitarity_error"],
            "max_global_unitarity_error": analysis["max_global_unitarity_error"],
            "max_purity_error": analysis["max_purity_error"],
            "max_entropy_complement_error": analysis["max_entropy_complement_error"],
            "runtime_seconds": round(runtime_s, 3),
        },
    }
