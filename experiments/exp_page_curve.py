"""T-012/T-013: Toy Page curve from random-unitary black-hole evaporation.

T-012 runs the N=64 baseline ensemble, checks unitarity/purity/complement
identities and records H-017 (toy model) and H-018 (physical relevance,
HYPOTHESIS). T-013 runs the finite-size scaling ensemble N=16,32,64,128, the
exact Haar Page-average comparison and a non-unitary reset control, recording
H-019 and H-020. No claim is made that the toy model resolves the information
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


# ---------------------------------------------------------------------------
# T-013: finite-size scaling and negative controls
# ---------------------------------------------------------------------------


def run_scaling(task: dict, ctx: dict) -> dict:
    """Run T-013 finite-size scaling and non-unitary reset control."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_scaling_checks()
    s = extra["scaling"]
    c = extra["control"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c3 = [
        by_name["numeric_scaling_turnover_all_sizes"],
        by_name["numeric_scaling_standard_errors"],
        by_name["numeric_page_prediction_agreement"],
        by_name["numeric_deficit_residual_decrease"],
        by_name["numeric_deterministic_rerun"],
        by_name["numeric_scaling_global_purity_unitarity"],
        by_name["critic_scaling_scope"],
    ]
    checks_c4 = [
        by_name["numeric_control_fails_turnover"],
        by_name["numeric_control_fails_purity_recovery"],
        by_name["numeric_control_standard_errors"],
        by_name["numeric_deterministic_rerun"],
        by_name["critic_control_scope"],
    ]

    scaling_table = "; ".join(
        f"K={row['K']} (N={row['N']}, central steps {row['central_indices']}): "
        f"S={row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}, "
        f"bound={row['schmidt_bound']:.4f}, observed deficit={row['observed_deficit']:.4f}, "
        f"exact Page deficit={row['page_deficit']:.4f}, residual={row['deficit_residual']:+.4f} "
        f"(z={row['deficit_z']:+.2f})"
        for row in s["rows"]
    )
    even_resid_text = "[" + ", ".join(f"{x:.4f}" for x in s["even_abs_residuals"]) + "]"
    odd_resid_text = "[" + ", ".join(f"{x:.4f}" for x in s["odd_abs_residuals"]) + "]"
    max_rerun_scaling_diff = max(
        abs(a - b)
        for ra, rb in zip(s["rows"], extra["rerun"]["rows"])
        for a, b in zip(ra["mean_curve"], rb["mean_curve"])
    )
    max_rerun_control_entropy_diff = max(
        abs(a - b) for a, b in zip(c["mean_curve"], extra["control_rerun"]["mean_curve"])
    )
    max_rerun_control_purity_diff = max(
        abs(a - b)
        for a, b in zip(c["purity_mean_curve"], extra["control_rerun"]["purity_mean_curve"])
    )
    claims = [
        {
            "claim": make_claim(
                "C-PAGE-3",
                "Finite-size scaling of the random-unitary Page curve matches the exact Page average within the tested model",
                f"For N=16,32,64,128 (d=2, K=4,5,6,7) with {s['n_seeds']} fixed seeds and exact dense entropies, "
                f"the central observed deficit agrees with the exact Haar Page-average deficit "
                f"S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n) for m<=n: {scaling_table}. "
                f"The maximum absolute deficit residual is {s['max_abs_deficit_residual']:.4f} "
                f"(threshold {pc.MAX_ABS_DEFICIT_RESIDUAL}) and the maximum |z| is {s['max_abs_deficit_z']:.2f} "
                f"(threshold {pc.MAX_ABS_DEFICIT_Z}). The absolute residual decreases in the two-point parity "
                f"comparisons: even K ({even_resid_text}, decreasing={s['even_residual_decreasing']}) and odd K "
                f"({odd_resid_text}, decreasing={s['odd_residual_decreasing']}); this is a finite-size observation "
                f"only, with no asymptotic trend claimed. Every seed turns over "
                f"at a central step, with maximum final entropy {s['max_final_entropy']:.2e} and maximum Schmidt-bound "
                f"violation {s['max_schmidt_bound_violation']:.2e}. A deterministic rerun matches all scaling mean "
                f"curves, central deficits and reset-control mean curves/purities to <= 1e-12. For odd K the Page "
                f"crossing lies between the two central steps; the central entropy is the average of those two steps "
                f"and the bound is ln(2^floor(K/2)). This is a NUMERICALLY_SUPPORTED finite-size toy-model result only.",
                assumptions=[
                    "Finite-dimensional random-unitary toy model: N=d^K with d=2 and K=4,5,6,7 (N=16,32,64,128); B_0 starts pure |0...0> and radiation starts empty",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{K-k}; an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins radiation, and B_k is traced out",
                    f"Fixed seeds are {s['seeds'][0]}..{s['seeds'][-1]} ({s['n_seeds']} seeds); mean and standard error use sample standard deviation with ddof=1",
                    "Exact dense diagonalization of Schmidt spectra is used for all N<=128; no approximation is required",
                    "For even K the central step is k=K/2 with dim B=dim R=2^{K/2}; for odd K the two central steps k=floor(K/2) and k=ceil(K/2) are averaged and the bound is min(dim B, dim R) ln 2 = ln(2^floor(K/2))",
                    f"Predeclared numerical thresholds: maximum |deficit residual| <= {pc.MAX_ABS_DEFICIT_RESIDUAL}, maximum |z| <= {pc.MAX_ABS_DEFICIT_Z}, relative SEM <= {pc.MAX_CENTRAL_RELATIVE_SEM:.0%}",
                ],
                scope=(
                    "Numerical finite-size statement for the tested random-unitary toy model at N=16,32,64,128, "
                    "d=2, K=4,5,6,7 and 64 fixed seeds only. The exact Page average is used as a finite-size "
                    "reference; no asymptotic limit beyond N=128, no scaling exponent extrapolation, and no physical "
                    "Hawking radiation, black-hole geometry, quantum-gravity or information-paradox claim is made. "
                    "Physical relevance H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-013",
                hypothesis_id="H-019",
            ),
            "checks": as_checks(checks_c3),
        },
        {
            "claim": make_claim(
                "C-PAGE-4",
                "A non-unitary reset control removes the toy Page turnover and fails to recover global purity",
                f"In the non-unitary reset control at N=64, K=6, d=2 with {c['n_seeds']} fixed seeds, the same "
                f"Haar-random unitaries act on the current black-hole factor, but after each emission the remaining "
                f"black hole is reset to pure |0...0>. The mean radiation entropy curve is {c['mean_curve']} "
                f"with standard errors {c['sem_curve']}: it is monotone non-decreasing for all {c['n_seeds']} seeds "
                f"({c['all_monotone_nondecreasing']}), turnover seeds={c['turnover_seed_count']}/{c['n_seeds']}, "
                f"and final mean entropy is {c['final_mean_entropy']:.4f} +- {c['final_sem_entropy']:.4f}. "
                f"The final global purity has mean {c['final_mean_purity']:.4f}, minimum {c['final_min_purity']:.4f} "
                f"and maximum {c['final_max_purity']:.4f}, with maximum purity error {c['max_purity_error']:.4f} "
                f"(threshold > {pc.CONTROL_MIN_PURITY_ERROR}); the final mean purity is below "
                f"{pc.CONTROL_MAX_MEAN_FINAL_PURITY} and the final maximum purity is below "
                f"{pc.CONTROL_MAX_FINAL_PURITY}. Individual Haar unitaries remain unitary to "
                f"{c['max_unitarity_error']:.2e}, so the loss of purity and the absence of turnover come from the "
                f"reset, not from numerical non-unitarity of U_k. A deterministic rerun matches the control mean "
                f"entropy and purity curves to <= 1e-12. This is a NUMERICALLY_SUPPORTED negative-control result only.",
                assumptions=[
                    "Same N=64, K=6, d=2 Haar-unitary sequence and 64 fixed seeds as the T-013 scaling model at K=6",
                    "After each emission the remaining black-hole factor B_k is reset to the pure state |0...0>; this is an explicitly non-unitary operation",
                    "Radiation density matrix is propagated as rho_R(k)=rho_R(k-1) (x) rho_E(k) because the reset destroys correlations between the remaining black hole and prior radiation",
                    "Final global purity after reset is Tr(rho_R(K)^2); exact dense diagonalization is used",
                    f"Predeclared control thresholds: zero turnover seeds, final mean entropy > {pc.CONTROL_MIN_FINAL_ENTROPY}, final maximum purity < {pc.CONTROL_MAX_FINAL_PURITY}, final mean purity < {pc.CONTROL_MAX_MEAN_FINAL_PURITY}, maximum purity error > {pc.CONTROL_MIN_PURITY_ERROR}",
                ],
                scope=(
                    "Deliberately non-unitary negative control in a finite-dimensional toy model only. It shows "
                    "that destroying the correlations between the remaining black hole and radiation removes "
                    "the turnover and purity recovery in this toy model. It is not a physical model of "
                    "black-hole evaporation, does not claim that nature is non-unitary, and does not resolve or "
                    "support any claim about the information paradox; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-013",
                hypothesis_id="H-020",
            ),
            "checks": as_checks(checks_c4),
        },
    ]

    scaling_rows = "\n".join(
        f"| {row['K']} | {row['N']} | {row['central_indices']} | "
        f"{row['central_mean_entropy']:.4f} +- {row['central_sem']:.4f} | "
        f"{row['schmidt_bound']:.4f} | {row['observed_deficit']:.4f} | "
        f"{row['page_deficit']:.4f} | {row['deficit_residual']:+.4f} | {row['deficit_z']:+.2f} |"
        for row in s["rows"]
    )
    mean_curve_rows = "\n".join(
        f"| {row['K']} | {row['N']} | " + ", ".join(f"{x:.4f}" for x in row["mean_curve"]) + " |"
        for row in s["rows"]
    )
    control_rows = "\n".join(
        f"| {k} | {c['mean_curve'][k]:.4f} +- {c['sem_curve'][k]:.4f} | "
        f"{c['purity_mean_curve'][k]:.4f} +- {c['purity_sem_curve'][k]:.4f} |"
        for k in range(len(c["mean_curve"]))
    )
    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    theory_md = f"""# T-013 - Finite-size scaling and negative controls for the random-unitary Page curve

**Result:** For the finite-dimensional random-unitary toy model at
N = 16, 32, 64, 128 (d = 2, K = 4, 5, 6, 7) with {s['n_seeds']} fixed seeds, the central
entropy deficit agrees with the exact Haar Page-average deficit within a maximum
absolute residual of {s['max_abs_deficit_residual']:.4f} (maximum |z| = {s['max_abs_deficit_z']:.2f}),
and the absolute residual decreases in the two-point parity comparisons: even K
{even_resid_text}, odd K {odd_resid_text} — a finite-size observation only, with
no asymptotic trend claimed (C-PAGE-3, **NUMERICALLY_SUPPORTED**). The exact Page reference is
S_Page(m,n) = psi(mn+1) - psi(n+1) - (m-1)/(2n) for m <= n, with psi the digamma
function. For odd K the Page crossing lies between the two central steps, so the
central entropy is the average of those two steps and the Schmidt bound is
ln(2^floor(K/2)).

In the non-unitary reset control at N = {c['total_dim']}, K = {c['n_qubits']}, d = {c['d']}
and {c['n_seeds']} fixed seeds, the radiation entropy is monotone non-decreasing for all
seeds, no seed turns over, the final mean entropy is
{c['final_mean_entropy']:.4f} +- {c['final_sem_entropy']:.4f}, and the final global purity is
{c['final_mean_purity']:.4f} (maximum purity error {c['max_purity_error']:.4f}); C-PAGE-4,
**NUMERICALLY_SUPPORTED**.

**This is a toy model only.** No physical Hawking-radiation, black-hole-geometry,
quantum-gravity or information-paradox claim is made. No asymptotic scaling
exponent beyond the tested N <= 128 is claimed. H-019 and H-020 are the
finite-size and control hypotheses; H-018 and H-008 remain **HYPOTHESIS**.

## Model and equations

- Initial state: pure |0...0> on B_0 with dimension N = d^K; radiation starts empty.
- At step k = 1..K, B_{{k-1}} = B_k (x) E_k with dim E_k = 2 and
dim B_k = 2^{{K-k}}. An independent Haar-random unitary U_k acts on B_{{k-1}},
E_k joins the radiation, and B_k is traced out:
  S_R(k) = -Tr rho_R(k) ln rho_R(k),  rho_R(k) = Tr_{{B_k}} |psi_k><psi_k|.
- The global state stays pure, so S_R(k) = S_{{B_k}}(k); at k = K the remaining
black hole has dimension 1 and S_R(K) = 0.
- Schmidt bound: 0 <= S_R(k) <= min(k, K-k) ln 2.
- Central Page time: for even K, k = K/2 with dim B_k = dim R_k = 2^{{K/2}};
for odd K, the two central steps k = floor(K/2) and k = ceil(K/2) are averaged
and the bound is ln(2^floor(K/2)).
- Observed central deficit: Delta_obs(K) = bound - central mean entropy.
- Exact Page average deficit: Delta_Page(K) = bound - S_Page(m,n), where
  m = 2^floor(K/2), n = 2^ceil(K/2) (so m <= n).
- Residual: r(K) = Delta_obs(K) - Delta_Page(K); z = r / SEM(central entropy).
- Seeds: {s['seeds'][0]}..{s['seeds'][-1]} ({s['n_seeds']} fixed seeds); exact dense
diagonalization for all N <= 128.

## Finite-size scaling table

| K | N | central steps | central mean S +- SEM | Schmidt bound | observed deficit | exact Page deficit | residual | z |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{scaling_rows}

Mean radiation entropy curve for k = 0..K (seed mean):

| K | N | mean S_R(k), k=0..K |
| --- | --- | --- |
{mean_curve_rows}

- Every seed turns over at a central step and ends at entropy <= {s['max_final_entropy']:.2e}.
- Maximum Schmidt-bound violation across all sizes and seeds: {s['max_schmidt_bound_violation']:.2e}.
- Maximum unitarity error: {s['max_unitarity_error']:.2e}; maximum global purity error: {s['max_purity_error']:.2e};
  maximum |S_R-S_B|: {s['max_schmidt_entropy_error']:.2e}.
- Deterministic rerun: scaling mean-curve difference <= {max_rerun_scaling_diff:.2e}; reset-control entropy/purity differences <= {max_rerun_control_entropy_diff:.2e} / {max_rerun_control_purity_diff:.2e}.

## Negative control: non-unitary reset

After each emission the remaining black hole is reset to pure |0...0>; this is
explicitly non-unitary and destroys its correlations with radiation. The same
Haar unitaries are used, and individual U_k remain unitary to {c['max_unitarity_error']:.2e}.

| k | control mean S_R(k) +- SEM | mean global purity +- SEM |
| --- | --- | --- |
{control_rows}

- All {c['n_seeds']} seeds are monotone non-decreasing; turnover seeds = {c['turnover_seed_count']}/{c['n_seeds']}.
- Final mean entropy = {c['final_mean_entropy']:.4f} +- {c['final_sem_entropy']:.4f}; final mean purity = {c['final_mean_purity']:.4f}.
- Maximum purity error = {c['max_purity_error']:.4f}.

## Checks

{check_rows}

## Scope and limitations

- This is a finite-dimensional random-unitary toy model at N = 16, 32, 64, 128
  (d = 2, K = 4, 5, 6, 7) and 64 fixed seeds only. No asymptotic exponent beyond
  the tested N is extracted or claimed.
- For odd K there is no integer central step with equal black-hole and radiation
  dimensions; averaging the two central steps is a finite-size convention and is
  stated explicitly. The residual decrease is a two-point comparison per parity,
  not an asymptotic trend or exponent.
- The exact Page average is used as a finite-size reference, not as a derivation
  of physical Hawking radiation. The model has no geometry, metric, horizon,
  temperature, greybody factors or semiclassical field content.
- The reset control is deliberately non-unitary. It tests the role of unitary
  correlations in this toy model and is not a physical evaporation model or a
  claim that nature is non-unitary.
- The model does not resolve the black-hole information paradox. H-018 and H-008
  remain **HYPOTHESIS**.

## Runtime

Runtime for this experiment: {runtime_s:.3f} s; limit 600 s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-013",
            "title": "Finite-size scaling and negative controls for the random-unitary Page curve",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-019",
                "title": "Finite-size scaling of the random-unitary Page curve agrees with the exact Page average",
                "statement": (
                    "In the tested finite-dimensional random-unitary toy model with N=16,32,64,128 "
                    "(d=2, K=4,5,6,7) and 64 fixed seeds, the central observed entropy deficit agrees with "
                    "the exact Haar Page-average deficit within a maximum absolute residual of 0.03 "
                    "(maximum |z| <= 3), every seed turns over at a central step, and the absolute "
                    "deficit residual decreases along even K (4->6) and odd K (5->7); for odd K the "
                    "central entropy is the average of the two central steps."
                ),
                "claim_id": "C-PAGE-3",
                "notes": (
                    "Proposed and numerically supported by T-013 only for N=16,32,64,128, d=2, "
                    "K=4,5,6,7 and 64 fixed seeds (C-PAGE-3). Extra seeds were used for the scaling "
                    "ensemble than in T-012 (64 vs 24). The residual decrease is a two-point comparison "
                    "per parity, not an asymptotic trend. No asymptotic exponent beyond N=128 and no "
                    "physical Hawking, quantum-gravity or information-paradox claim is made. "
                    "Toy-model statement only."
                ),
            },
            {
                "id": "H-020",
                "title": "Unitary correlations are necessary for the toy Page turnover and purity recovery",
                "statement": (
                    "In the N=64, K=6, d=2 random-unitary toy model with 64 fixed seeds, replacing "
                    "unitary evolution by a non-unitary reset of the remaining black hole to a pure "
                    "state after each emission removes the entropy turnover and leaves the radiation "
                    "mixed (final mean purity < 0.2, maximum purity error > 0.5), while individual "
                    "Haar unitaries remain unitary."
                ),
                "claim_id": "C-PAGE-4",
                "notes": (
                    "Proposed and numerically supported by T-013 as a deliberately non-unitary "
                    "negative control at N=64 (C-PAGE-4). It is not a physical evaporation model and "
                    "does not claim that nature is non-unitary; no claim about resolving the "
                    "information paradox is made. H-018 and H-008 remain HYPOTHESIS."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Study subsystem-resolved entropies and scrambling diagnostics in the random-unitary evaporation toy model without claiming physical Hawking radiation.",
            "Test asymptotic scaling of the Page deficit for N=256,512 with matrix-free or Lanczos methods and alternative controls.",
            "Compare random-unitary emission with a thermal or greybody-inspired emission model as a toy, keeping physical interpretation HYPOTHESIS.",
        ],
        "metrics": {
            "k_values": s["k_values"],
            "n_seeds": s["n_seeds"],
            "scaling_rows": [
                {
                    "K": row["K"],
                    "N": row["N"],
                    "central_indices": row["central_indices"],
                    "central_mean_entropy": row["central_mean_entropy"],
                    "central_sem": row["central_sem"],
                    "schmidt_bound": row["schmidt_bound"],
                    "observed_deficit": row["observed_deficit"],
                    "page_average_entropy": row["page_average_entropy"],
                    "page_deficit": row["page_deficit"],
                    "deficit_residual": row["deficit_residual"],
                    "deficit_z": row["deficit_z"],
                    "all_turn_over": row["all_turn_over"],
                    "peak_index_counts": row["peak_index_counts"],
                    "final_mean_entropy": row["final_mean_entropy"],
                }
                for row in s["rows"]
            ],
            "even_abs_residuals": s["even_abs_residuals"],
            "odd_abs_residuals": s["odd_abs_residuals"],
            "max_abs_deficit_residual": s["max_abs_deficit_residual"],
            "max_abs_deficit_z": s["max_abs_deficit_z"],
            "max_unitarity_error": s["max_unitarity_error"],
            "max_purity_error": s["max_purity_error"],
            "control_mean_curve": c["mean_curve"],
            "control_sem_curve": c["sem_curve"],
            "control_turnover_seed_count": c["turnover_seed_count"],
            "control_all_monotone_nondecreasing": c["all_monotone_nondecreasing"],
            "control_final_mean_entropy": c["final_mean_entropy"],
            "control_final_sem_entropy": c["final_sem_entropy"],
            "control_final_mean_purity": c["final_mean_purity"],
            "control_max_purity_error": c["max_purity_error"],
            "control_max_unitarity_error": c["max_unitarity_error"],
            "runtime_seconds": round(runtime_s, 3),
        },
    }
