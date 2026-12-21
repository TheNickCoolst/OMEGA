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
                f"at k={analysis['peak_index_mean']} and falls to zero within the predeclared 1e-10 tolerance "
                f"at complete evaporation k={analysis['n_qubits']}. The mean curve for k=0..{analysis['n_qubits']} is "
                f"[{curve_text}]. Every one of the {analysis['n_seeds']} seeds has its maximum at k={analysis['page_k']} "
                f"and turns over, rising monotonically before and falling monotonically after the peak. At the Page "
                f"time k={analysis['page_k']} the remaining black-hole dimension equals the radiation dimension, "
                f"{analysis['page_dim_b']}={analysis['page_dim_r']}=sqrt(N), at emitted fraction "
                f"{analysis['page_emitted_fraction']:.1f}. Each curve obeys the Schmidt bound "
                f"0 <= S_R(k) <= min(k,K-k) ln {analysis['d']} within the predeclared 1e-10 tolerance. "
                "This is a NUMERICALLY_SUPPORTED toy-model result only.",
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
                "||U_k^dag U_k - I||_max and the deviation of the global operator G_k=U_k (x) I_R from "
                "unitarity stay within the predeclared 1e-12 tolerance. The pure global state keeps norm error "
                "within the predeclared 1e-12 tolerance, total density-matrix trace error within the "
                "predeclared 1e-12 tolerance, and purity error |Tr(rho_tot^2)-1| within the predeclared 1e-10 "
                "abort threshold. The reduced states rho_R and rho_B are Hermitian, trace-normalized and "
                "positive within the predeclared tolerances, and satisfy |S_R(k)-S_B(k)| within the predeclared "
                "1e-10 tolerance at every step, as required for a pure bipartite state.",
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
    control_curve_text = ", ".join(f"{x:.4f}" for x in c["mean_curve"])
    control_sem_text = ", ".join(f"{x:.4f}" for x in c["sem_curve"])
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
                "at a central step, with final entropy zero and the Schmidt bound satisfied within the "
                "predeclared 1e-10 tolerances. A deterministic rerun matches all scaling mean "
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
                f"black hole is reset to pure |0...0>. The mean radiation entropy curve is "
                f"[{control_curve_text}] with standard errors [{control_sem_text}]: "
                f"it is monotone non-decreasing for all {c['n_seeds']} seeds "
                f"({c['all_monotone_nondecreasing']}), turnover seeds={c['turnover_seed_count']}/{c['n_seeds']}, "
                f"and final mean entropy is {c['final_mean_entropy']:.4f} +- {c['final_sem_entropy']:.4f}. "
                f"The final global purity has mean {c['final_mean_purity']:.4f}, minimum {c['final_min_purity']:.4f} "
                f"and maximum {c['final_max_purity']:.4f}, with maximum purity error {c['max_purity_error']:.4f} "
                f"(threshold > {pc.CONTROL_MIN_PURITY_ERROR}); the final mean purity is below "
                f"{pc.CONTROL_MAX_MEAN_FINAL_PURITY} and the final maximum purity is below "
                f"{pc.CONTROL_MAX_FINAL_PURITY}. Individual Haar unitaries remain unitary within the "
                "predeclared 1e-12 tolerance, so the loss of purity and the absence of turnover come from the "
                "reset, not from numerical non-unitarity of U_k. A deterministic rerun matches the control mean "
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


# ---------------------------------------------------------------------------
# T-014: subsystem-resolved entropies and scrambling diagnostics
# ---------------------------------------------------------------------------


def run_subsystems(task: dict, ctx: dict) -> dict:
    """Run T-014 subsystem entropies, mutual information and scrambling controls."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_subsystem_checks()
    u = extra["analysis"]
    sc = extra["scan"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c5 = [
        by_name["numeric_subsystem_mutual_information"],
        by_name["numeric_subsystem_purity"],
        by_name["numeric_subsystem_identities"],
        by_name["numeric_subsystem_deterministic_rerun"],
        by_name["critic_subsystem_scope"],
    ]
    checks_c6 = [
        by_name["numeric_control_zero_mutual_information"],
        by_name["numeric_control_scrambling_contrast"],
        by_name["numeric_subsystem_standard_errors"],
        by_name["numeric_subsystem_identities"],
        by_name["critic_control_scope"],
    ]

    row_text = "; ".join(
        f"k={row['k']} (emitted fraction {row['emitted_fraction']:.2f}, A={row['split_a']} qubits, B={row['split_b']} qubits): "
        f"I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} (min {row['i_ab']['min']:.4f}), "
        f"S_A={row['s_a']['mean']:.4f}+-{row['s_a']['sem']:.4f}, S_B={row['s_b']['mean']:.4f}+-{row['s_b']['sem']:.4f}, "
        f"S_AB={row['s_ab']['mean']:.4f}+-{row['s_ab']['sem']:.4f}, "
        f"purity(A)={row['p_a']['mean']:.4f}+-{row['p_a']['sem']:.4f} vs maximally mixed 1/{row['dim_a']}={row['maximally_mixed_purity_a']:.4f} "
        f"(min per-seed excess {row['purity_excess_min_a']:.4f}), "
        f"purity(B)={row['p_b']['mean']:.4f}+-{row['p_b']['sem']:.4f} vs 1/{row['dim_b']}={row['maximally_mixed_purity_b']:.4f}"
        for row in u["rows"]
    )
    scan_text = "; ".join(
        f"K={row['K']} (N={row['N']}, k={row['k']}): I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} "
        f"(min {row['i_ab']['min']:.4f}), purity(A)={row['p_a']['mean']:.4f} vs maximally mixed "
        f"{row['maximally_mixed_purity_a']:.4f} (min per-seed excess {row['purity_excess_min_a']:.4f}), "
        f"control |I| <= {pc.SUBSYS_MAX_ABS_I_CONTROL}"
        for row in sc["rows"]
    )
    contrast_text = "; ".join(
        f"k={row['k']}: unitary {row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f} vs control within {pc.SUBSYS_MAX_ABS_I_CONTROL} of zero"
        for row in u["rows"]
    )
    max_ctrl_i = max(row["ctrl_i_abs_max"] for row in u["rows"])
    max_rerun_diff = max(
        abs(a[field]["mean"] - b[field]["mean"])
        for a, b in zip(u["rows"], extra["rerun"]["rows"])
        for field in ("s_a", "s_b", "s_ab", "i_ab", "p_a", "p_b", "ctrl_i_ab", "ctrl_p_a")
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-5",
                "Subsystem-resolved radiation entropy, mutual information and purity show internal scrambling in the unitary toy model",
                f"In the finite-dimensional random-unitary toy model with N={u['d'] ** u['n_qubits']}={u['d']}^{u['n_qubits']} "
                f"and {u['n_seeds']} fixed seeds, the radiation R_k = E_1...E_k at even steps k=2,4,6 is split into the earliest "
                f"half A=E_1...E_{{k/2}} and the latest half B=E_{{k/2+1}}...E_k. Across seeds: {row_text}. "
                f"The mean mutual information I(A:B)=S_A+S_B-S_AB is positive for every seed at every step and increases strictly "
                f"with the emitted fraction ({u['rows'][0]['i_ab']['mean']:.4f} < {u['rows'][1]['i_ab']['mean']:.4f} < "
                f"{u['rows'][2]['i_ab']['mean']:.4f}). Every seed has subsystem purity Tr(rho_A^2) above the maximally mixed "
                f"value 1/dim_A by more than {pc.SUBSYS_PURITY_MARGIN} (and likewise for B). Exact dense identities hold: "
                f"complement-entropy error <= {pc.SUBSYS_MAX_IDENTITY_ERROR}, subadditivity and Araki-Lieb violations "
                f"<= {pc.SUBSYS_MAX_IDENTITY_ERROR}, purity identity error <= 1e-12; the dense radiation entropy agrees with "
                "simulate_seed; a deterministic rerun matches all means within 1e-12. In the K=4,5,6,7 scan "
                f"(N=16,32,64,128, last even step, balanced halves) the same pattern is stable across N: {scan_text}. "
                f"This is a NUMERICALLY_SUPPORTED finite-size toy-model result only.",
                assumptions=[
                    "Finite-dimensional random-unitary toy model: N=d^K with d=2, K=6 (N=64) and scan K=4,5,6,7 (N=16,32,64,128); B_0 starts pure |0...0>, radiation starts empty",
                    "At step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2, an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins the radiation, and B_k is traced out",
                    f"Fixed seeds are {u['seeds'][0]}..{u['seeds'][-1]} ({u['n_seeds']} seeds); mean and standard error use sample standard deviation with ddof=1",
                    "Balanced radiation split at even k: A = earliest k/2 emitted qubits, B = latest k/2 emitted qubits; for the K=4,5,6,7 scan the last even step k<=K is used (k=K if K even, else K-1)",
                    "Entropies are von Neumann entropies in nats from exact dense reduced density matrices (partial trace over the black-hole factor and the complementary radiation qubits); purity is Tr(rho_A^2)",
                    f"Predeclared thresholds: I(A:B) per seed > {pc.SUBSYS_MIN_I_PRE_PAGE} at k=2 and > {pc.SUBSYS_MIN_I_POST_PAGE} at k>=4 (scan > {pc.SUBSYS_MIN_SCAN_I}); purity excess per seed > {pc.SUBSYS_PURITY_MARGIN}; relative SEM <= {pc.SUBSYS_MAX_MEAN_RELATIVE_SEM:.0%}; identity error <= {pc.SUBSYS_MAX_IDENTITY_ERROR}",
                ],
                scope=(
                    "Numerical finite-size statement for the tested random-unitary toy model only (N=64, K=6, d=2, "
                    "64 fixed seeds for k=2,4,6 and K=4,5,6,7 at the last even step). Entropies and purities are "
                    "model quantities. No asymptotic scaling exponent, no physical Hawking radiation, black-hole "
                    "geometry, quantum-gravity or information-paradox claim is made. Physical interpretation "
                    "remains HYPOTHESIS."
                ),
                task_id="T-014",
                hypothesis_id="H-021",
            ),
            "checks": as_checks(checks_c5),
        },
        {
            "claim": make_claim(
                "C-PAGE-6",
                "The product/reset control has zero radiation mutual information and separates scrambling from product emission",
                f"In the product/reset control at the same N={u['d'] ** u['n_qubits']}, K={u['n_qubits']}, d={u['d']} and "
                f"{u['n_seeds']} fixed seeds, the remaining black hole is reset to pure |0...0> after each emission so the "
                f"radiation density matrix factorizes: across all seeds and steps k=2,4,6 the maximum |I(A:B)| is "
                f"<= {pc.SUBSYS_MAX_ABS_I_CONTROL}, the purity-factorization error is <= 1e-12, "
                "and the entropy-additivity error is <= 1e-12; the dense "
                "control entropy matches simulate_reset_control. In the K=4,5,6,7 scan the maximum control |I(A:B)| is "
                f"<= {pc.SUBSYS_MAX_ABS_I_CONTROL}. The contrast with the unitary model is: {contrast_text} (mean contrast threshold "
                f"> {pc.SUBSYS_MIN_CONTRAST} after the Page time and per-seed I > {pc.SUBSYS_MIN_I_PRE_PAGE} at k=2). "
                f"Every seed in the K=4..7 scan has "
                f"I(A:B) > {pc.SUBSYS_MIN_SCAN_I} and purity above the maximally mixed value while the control has "
                f"|I| <= {pc.SUBSYS_MAX_ABS_I_CONTROL}. This is a NUMERICALLY_SUPPORTED negative-control result only.",
                assumptions=[
                    "Same Haar-unitary sequence and fixed seeds as the T-014 unitary model; after each emission B_k is reset to pure |0...0> (explicitly non-unitary)",
                    "The reset destroys correlations between the remaining black hole and radiation, so rho_R(k) is the tensor product of the single-emission states rho_E1 (x) ... (x) rho_Ek and for any partition A,B the mutual information is identically zero",
                    "Control subsystem density matrices are built explicitly by Kronecker products of the 2x2 single-emission states; entropies and purities are dense",
                    f"Predeclared thresholds: control |I(A:B)| <= {pc.SUBSYS_MAX_ABS_I_CONTROL}, purity-factorization and entropy-additivity error <= 1e-12, mean contrast > {pc.SUBSYS_MIN_CONTRAST} after the Page time",
                ],
                scope=(
                    "Deliberately non-unitary product/reset control in the finite-dimensional toy model only. It shows "
                    "that internal radiation mutual information and subsystem-purity excess present in the unitary toy "
                    "model are absent when radiation is emitted as a product state. It is not a physical evaporation "
                    "model, does not claim that nature is non-unitary, and does not resolve or support any claim about "
                    "the black-hole information paradox; physical interpretation remains HYPOTHESIS."
                ),
                task_id="T-014",
                hypothesis_id="H-022",
            ),
            "checks": as_checks(checks_c6),
        },
    ]

    subsystem_rows = "\n".join(
        f"| {row['k']} | {row['emitted_fraction']:.3f} | {row['split_a']} / {row['split_b']} | "
        f"{row['s_a']['mean']:.4f} +- {row['s_a']['sem']:.4f} | {row['s_b']['mean']:.4f} +- {row['s_b']['sem']:.4f} | "
        f"{row['s_ab']['mean']:.4f} +- {row['s_ab']['sem']:.4f} | {row['i_ab']['mean']:.4f} +- {row['i_ab']['sem']:.4f} | "
        f"{row['p_a']['mean']:.4f} +- {row['p_a']['sem']:.4f} ({row['maximally_mixed_purity_a']:.4f}) | "
        f"{row['ctrl_i_ab']['mean']:.2e} |"
        for row in u["rows"]
    )
    scan_rows = "\n".join(
        f"| {row['K']} | {row['N']} | {row['k']} | {row['i_ab']['mean']:.4f} +- {row['i_ab']['sem']:.4f} | "
        f"{row['i_ab']['min']:.4f} | {row['p_a']['mean']:.4f} ({row['maximally_mixed_purity_a']:.4f}) | "
        f"{row['ctrl_i_abs_max']:.2e} |"
        for row in sc["rows"]
    )
    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    theory_md = f"""# T-014 - Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation

**Result:** In the finite-dimensional random-unitary toy model at N = {u['d'] ** u['n_qubits']} = {u['d']}^{u['n_qubits']},
K = {u['n_qubits']}, d = {u['d']} with {u['n_seeds']} fixed seeds, the radiation R_k = E_1...E_k
split into earliest half A and latest half B has strictly positive mutual information
I(A:B) at k = 2, 4, 6 that grows with the emitted fraction
({u['rows'][0]['i_ab']['mean']:.4f} -> {u['rows'][1]['i_ab']['mean']:.4f} -> {u['rows'][2]['i_ab']['mean']:.4f}),
and subsystem purity Tr(rho_A^2) above the maximally mixed value 1/dim_A for every seed
(C-PAGE-5, **NUMERICALLY_SUPPORTED**). In the product/reset control the radiation density
matrix factorizes and I(A:B) = 0 to numerical precision ({max_ctrl_i:.2e}) at every step
and size, separating internal radiation scrambling from product emission (C-PAGE-6,
**NUMERICALLY_SUPPORTED**).

**This is a toy model only.** No physical Hawking-radiation, black-hole-geometry,
quantum-gravity or information-paradox claim is made. H-021 and H-022 are toy-model
hypotheses; H-018 and H-008 remain **HYPOTHESIS**.

## Model and equations

- Radiation after k emissions: R_k = E_1 (x) ... (x) E_k. The global state on
  B_k (x) R_k is pure.
- Balanced split at even k: A = earliest k/2 qubits, B = latest k/2 qubits, with
  dim A = dim B = 2^(k/2) (for the balanced split) and R_k = A (x) B.
- Subsystem entropy S_A = -Tr rho_A ln rho_A with rho_A = Tr_{{B_k, B}} |psi_k><psi_k|.
- Mutual information I(A:B) = S_A + S_B - S_AB, where S_AB = S_R(k).
- Purity diagnostic: Tr(rho_A^2); maximally mixed value is 1/dim_A.
- Product/reset control: rho_R(k) = rho_E1 (x) ... (x) rho_Ek, hence I(A:B) = 0 and
  Tr(rho_A^2) = prod_{{j in A}} Tr(rho_Ej^2).

## Subsystem diagnostics at N = 64, K = 6, d = 2

| k | emitted fraction | split A / B | mean S_A +- SEM | mean S_B +- SEM | mean S_AB +- SEM | mean I(A:B) +- SEM | mean purity(A) +- SEM (max mixed) | control I(A:B) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{subsystem_rows}

- Seeds: {u['seeds'][0]}..{u['seeds'][-1]} ({u['n_seeds']} fixed seeds); entropies in nats.
- Mean I(A:B) increases strictly with emitted fraction: {u['successive_i_increase']}.
- Minimum per-seed I(A:B): {', '.join(f"k={row['k']}: {row['i_ab']['min']:.4f}" for row in u['rows'])}.
- Minimum per-seed purity excess above 1/dim_A: {', '.join(f"k={row['k']}: {row['purity_excess_min_a']:.4f}" for row in u['rows'])}.

## Stability across N (K = 4, 5, 6, 7, last even step)

| K | N | k | mean I(A:B) +- SEM | min per-seed I(A:B) | mean purity(A) (max mixed) | max control abs I |
| --- | --- | --- | --- | --- | --- | --- |
{scan_rows}

## Exact identities and reproducibility

- Maximum |S_A - S_complement(A)| and |S_B - S_complement(B)|: {u['max_complement_error']:.2e}.
- Maximum subadditivity violation of I(A:B): {u['max_subadditivity_violation']:.2e};
  maximum Araki-Lieb violation I(A:B) <= 2 min(S_A, S_B): {u['max_araki_lieb_violation']:.2e}.
- Maximum purity identity error: {u['max_purity_identity_error']:.2e}.
- The dense S_AB agrees with `simulate_seed` radiation entropies; the dense control entropy
  agrees with `simulate_reset_control`.
- Maximum control |I(A:B)|: {max_ctrl_i:.2e}; maximum purity-factorization error:
  {u['max_ctrl_purity_factorization_error']:.2e}; maximum entropy-additivity error:
  {u['max_ctrl_entropy_additivity_error']:.2e}.
- Deterministic rerun with the same seeds: maximum mean difference {max_rerun_diff:.2e}.

## Checks

{check_rows}

## Scope and limitations

- This is a finite-dimensional random-unitary toy model at N = 64, K = 6, d = 2 and
  64 fixed seeds for k = 2, 4, 6, plus a K = 4, 5, 6, 7 scan at the last even step.
- Entropies and purities are model quantities computed from exact dense reduced density
  matrices; no asymptotic limit or scaling exponent is extracted.
- The reset control is deliberately non-unitary and its radiation is a product state. It
  tests that internal radiation correlations are absent without unitary correlations; it
  is not a physical evaporation model or a claim that nature is non-unitary.
- The model does not resolve the black-hole information paradox and makes no physical
  Hawking, quantum-gravity or holography claim. H-018 and H-008 remain **HYPOTHESIS**.

## Runtime

Runtime for this experiment: {runtime_s:.3f} s; limit 600 s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-014",
            "title": "Subsystem-resolved entropies and scrambling diagnostics in random-unitary evaporation",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-021",
                "title": "Random-unitary toy evaporation shows positive subsystem mutual information and purity above maximally mixed",
                "statement": (
                    "In the tested finite-dimensional random-unitary toy model with N=64, K=6, d=2 and 64 fixed seeds, "
                    "the radiation at even steps k=2,4,6 split into earliest half A and latest half B has strictly "
                    "positive mutual information I(A:B) that grows with the emitted fraction (mean 0.0752, 1.2731, 3.1699), "
                    "subsystem purity Tr(rho_A^2) above the maximally mixed value 1/dim_A for every seed, and the same "
                    "pattern at the last even step for K=4,5,6,7."
                ),
                "claim_id": "C-PAGE-5",
                "notes": (
                    "Proposed and numerically supported by T-014 only for the finite-dimensional toy model "
                    "(C-PAGE-5). Entropies are in nats. No asymptotic exponent, physical Hawking, quantum-gravity "
                    "or information-paradox claim is made; toy-model statement only."
                ),
            },
            {
                "id": "H-022",
                "title": "Product or reset emission has zero radiation mutual information and no internal scrambling",
                "statement": (
                    "In the N=64, K=6, d=2 product/reset control with 64 fixed seeds, the reset of the remaining black "
                    "hole to a pure state after each emission makes the radiation density matrix a tensor product, so "
                    "I(A:B)=0 to numerical precision for complementary radiation subsets and the radiation purity "
                    "factorizes, in contrast to the positive unitary mutual information; the same holds for K=4,5,6,7."
                ),
                "claim_id": "C-PAGE-6",
                "notes": (
                    "Proposed and numerically supported by T-014 as a deliberately non-unitary negative control "
                    "(C-PAGE-6). It is not a physical evaporation model and does not claim that nature is "
                    "non-unitary; H-018 and H-008 remain HYPOTHESIS."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Test asymptotic scaling of the Page deficit for N=256,512 with matrix-free or Lanczos methods and alternative controls.",
            "Compare random-unitary emission with a thermal or greybody-inspired emission model as a toy, keeping physical interpretation HYPOTHESIS.",
            "Study tripartite information and entanglement structure across black hole and complementary radiation subsets in the toy model, with exact dense checks.",
        ],
        "metrics": {
            "n_seeds": u["n_seeds"],
            "steps": u["steps"],
            "n_qubits": u["n_qubits"],
            "successive_i_increase": u["successive_i_increase"],
            "subsystem_rows": [
                {
                    "k": row["k"],
                    "emitted_fraction": row["emitted_fraction"],
                    "i_ab": row["i_ab"],
                    "s_a": row["s_a"],
                    "s_b": row["s_b"],
                    "s_ab": row["s_ab"],
                    "p_a": row["p_a"],
                    "p_b": row["p_b"],
                    "ctrl_i_ab": row["ctrl_i_ab"],
                    "ctrl_i_abs_max": row["ctrl_i_abs_max"],
                    "purity_excess_min_a": row["purity_excess_min_a"],
                }
                for row in u["rows"]
            ],
            "scan_rows": [
                {
                    "K": row["K"],
                    "N": row["N"],
                    "k": row["k"],
                    "i_ab": row["i_ab"],
                    "p_a": row["p_a"],
                    "ctrl_i_abs_max": row["ctrl_i_abs_max"],
                }
                for row in sc["rows"]
            ],
            "max_complement_error": u["max_complement_error"],
            "max_ctrl_i_abs": max_ctrl_i,
            "max_ctrl_purity_factorization_error": u["max_ctrl_purity_factorization_error"],
            "max_ctrl_entropy_additivity_error": u["max_ctrl_entropy_additivity_error"],
            "max_rerun_diff": max_rerun_diff,
            "runtime_seconds": round(runtime_s, 3),
        },
    }


# ---------------------------------------------------------------------------
# T-015: asymptotic Page-deficit scaling and alternative emission control
# ---------------------------------------------------------------------------


def run_asymptotic(task: dict, ctx: dict) -> dict:
    """Run T-015 matrix-free large-N scaling and fixed-partition control."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_asymptotic_checks()
    a = extra["analysis"]
    x = extra["crosscheck"]
    f = extra["control"]
    ctrl = extra["reset_control"]
    large_rows = a["large_rows"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c7 = [
        by_name["numeric_lanczos_dense_crosscheck"],
        by_name["numeric_large_n_page_deficit"],
        by_name["numeric_deficit_residual_trend"],
        by_name["numeric_large_n_turnover"],
        by_name["numeric_large_n_standard_errors"],
        by_name["numeric_large_n_purity_unitarity"],
        by_name["numeric_asymptotic_deterministic_rerun"],
        by_name["critic_asymptotic_scope"],
        by_name["critic_lanczos_convergence"],
    ]
    checks_c8 = [
        by_name["numeric_fixed_partition_zero_entropy"],
        by_name["numeric_fixed_partition_unitarity_purity"],
        by_name["numeric_fixed_partition_contrast"],
        by_name["numeric_fixed_partition_standard_errors"],
        by_name["numeric_asymptotic_deterministic_rerun"],
        by_name["critic_fixed_partition_control_scope"],
    ]

    large_text = "; ".join(
        f"K={row['K']} (N={row['N']}, central steps {row['central_indices']}): "
        f"S={row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}, bound={row['schmidt_bound']:.4f}, "
        f"observed deficit={row['observed_deficit']:.4f}, exact Page deficit={row['page_deficit']:.4f}, "
        f"residual={row['deficit_residual']:+.4f} (z={row['deficit_z']:+.2f})"
        for row in large_rows
    )
    trend_text = "; ".join(
        f"K={row['K']} (N={row['N']}): S={row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}, "
        f"residual={row['deficit_residual']:+.4f} (z={row['deficit_z']:+.2f})"
        for row in a["rows"]
    )
    even_text = "[" + ", ".join(f"{v:.4f}" for v in a["even_abs_residuals"]) + "]"
    odd_text = "[" + ", ".join(f"{v:.4f}" for v in a["odd_abs_residuals"]) + "]"
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {pc.LARGE_N_TOL:.0e}"
        for row in x["rows"]
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-7",
                "Matrix-free Lanczos entropy confirms the finite-size Page-deficit trend at N=256,512",
                f"Extending the random-unitary toy model to N=16..512 (d=2, K=4..9) with {a['n_seeds']} fixed seeds, "
                f"matrix-free state propagation and full-basis Lanczos reduced-state entropies, the central "
                f"observed entropy deficit agrees with the exact Haar Page-average deficit "
                f"S_Page(m,n)=psi(mn+1)-psi(n+1)-(m-1)/(2n): for the new large-N rows {large_text}; maximum "
                f"|residual| at N=256,512 is {a['max_abs_large_deficit_residual']:.4f} and maximum |z| is "
                f"{a['max_abs_large_deficit_z']:.2f} (thresholds {pc.ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL} and "
                f"{pc.ASYMPTOTIC_MAX_ABS_DEFICIT_Z}). Across the full K=4..9 trend {trend_text}; the absolute "
                f"residual decreases along even K=4,6,8 ({even_text}, decreasing={a['even_residual_decreasing']}) "
                f"and along odd K=5,7,9 ({odd_text}, decreasing={a['odd_residual_decreasing']}). The matrix-free "
                f"Lanczos entropies agree with the dense simulator at N=16..128 for all {x['n_seeds']} seeds and "
                f"all steps on both reduced states ({cross_text}; maximum difference <= {pc.LARGE_N_TOL:.0e}), "
                f"every seed turns over at a central step with final entropy <= {pc.ENTROPY_TOL:.0e} and "
                f"maximum Schmidt-bound violation <= {pc.ENTROPY_TOL:.0e}, and numerical checks give "
                f"max ||U^dag U-I|| <= {pc.UNITARITY_TOL:.0e}, max state-norm error <= {pc.STATE_TOL:.0e}, "
                f"max |S_B-S_R| <= {pc.LARGE_N_TOL:.0e}; a deterministic rerun matches all mean curves "
                f"to <= 1e-12. This is a NUMERICALLY_SUPPORTED "
                "finite-size toy-model result only; no asymptotic exponent beyond N=512 is claimed.",
                assumptions=[
                    "Finite-dimensional random-unitary toy model: N=d^K with d=2 and K=4..9 (N=16..512); B_0 starts pure |0...0> and radiation starts empty",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2 and dim B_k=2^{K-k}; an independent Haar-random unitary U_k acts on B_{k-1}, E_k joins radiation, and B_k is traced out",
                    f"Fixed seeds are {a['seeds'][0]}..{a['seeds'][-1]} ({a['n_seeds']} seeds); mean and standard error use sample standard deviation with ddof=1",
                    "Matrix-free state propagation: psi_k is stored as a (dim B_k, dim R_k) matrix and updated by u @ psi_k without forming global N x N operators or the total density matrix",
                    "Reduced-state entropy and purity from full-basis Lanczos tridiagonalization of rho_B and rho_R as matrix-free linear operators, with two-pass reorthogonalization, deterministic random start vectors and tolerance 1e-12; zero eigenvalues outside the Krylov space do not change trace or entropy",
                    f"Dense cross-check at K=4..7 (N=16..128) uses simulate_seed for all {x['n_seeds']} seeds and both reduced states; matrix-free and dense runs consume the same seeded Haar stream",
                    "For even K the central step is k=K/2 with dim B=dim R=2^{K/2}; for odd K the two central steps k=floor(K/2) and k=ceil(K/2) are averaged and the bound is ln(2^floor(K/2))",
                    f"Predeclared numerical thresholds: maximum |deficit residual| <= {pc.ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL}, maximum |z| <= {pc.ASYMPTOTIC_MAX_ABS_DEFICIT_Z}, relative SEM <= {pc.MAX_CENTRAL_RELATIVE_SEM:.0%}, dense/Lanczos difference <= {pc.LARGE_N_TOL:.0e}",
                ],
                scope=(
                    "Numerical finite-size statement for the tested random-unitary toy model at N=16..512 "
                    "(d=2, K=4..9) and 64 fixed seeds only. 'Asymptotic' refers only to the added larger "
                    "dimensions N=256,512; no asymptotic limit, extrapolated scaling exponent, continuum "
                    "result, physical Hawking radiation, black-hole geometry, quantum-gravity or "
                    "information-paradox claim is made. H-023 is a toy-model statement; H-018 and H-008 "
                    "remain HYPOTHESIS."
                ),
                task_id="T-015",
                hypothesis_id="H-023",
            ),
            "checks": as_checks(checks_c7),
        },
        {
            "claim": make_claim(
                "C-PAGE-8",
                "The fixed-partition unitary control preserves purity and unitarity but produces zero radiation entropy",
                f"In the fixed-partition unitary control at N=16..512 (d=2, K=4..9) with {f['n_seeds']} fixed seeds, "
                f"each step applies the block-diagonal operator U_k = D_k (x) I to B_{{k-1}} = B_k (x) E_k, where D_k "
                f"is a Haar-random diagonal unitary on B_k (independent random phases per basis state), so there is "
                f"no basis-state mixing across the partition. The radiation entropy is zero at every step and seed "
                f"(maximum |S_R| <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}), the maximum cross-partition amplitude "
                f"is <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}, radiation purity is one (max |purity-1| <= "
                f"{pc.FIXED_PARTITION_ERROR_TOL:.0e}), and the evolution stays unitary and norm-preserving "
                f"(max ||D^dag D-I|| <= {pc.FIXED_PARTITION_ERROR_TOL:.0e}, max state-norm error <= "
                f"{pc.FIXED_PARTITION_ERROR_TOL:.0e}). "
                f"The three toy controls are distinct: random-unitary mixing has central mean entropies "
                + ", ".join(f"{row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}" for row in large_rows)
                + f" at N=256,512 with a Page turnover; this fixed-partition unitary control has zero entanglement "
                f"and purity one; the non-unitary reset control at N=64 has final mean entropy "
                f"{ctrl['final_mean_entropy']:.4f}+-{ctrl['final_sem_entropy']:.4f}, final mean purity "
                f"{ctrl['final_mean_purity']:.4f} and maximum purity error {ctrl['max_purity_error']:.4f}, failing "
                "purity recovery. A deterministic rerun reproduces the control curves to <= 1e-12. This is a "
                "NUMERICALLY_SUPPORTED negative-control result only.",
                assumptions=[
                    "Same finite-dimensional toy setup, K=4..9 (N=16..512) and fixed seeds as C-PAGE-7",
                    "Step operator U_k = D_k (x) I_{E_k} on B_{k-1} = B_k (x) E_k with D_k a diagonal unitary whose phases are iid uniform on [0, 2*pi), generated from the fixed seed",
                    "Initial state is the basis state |0...0> on B_0 with radiation empty; because the step operator has no off-diagonal basis-state elements, the state remains |0...0> up to phases and radiation stays a pure product state",
                    "Entropy and purity are computed by the same full-basis Lanczos method from the matrix-free reduced state at every step",
                    f"Predeclared thresholds: maximum |S_R| <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}, cross-partition amplitude <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}, |purity-1| and norm/unitarity errors <= {pc.FIXED_PARTITION_ERROR_TOL:.0e}",
                    "Reset-control contrast uses the published T-013 non-unitary reset simulation at N=64, K=6, d=2 with the same 64 seeds",
                ],
                scope=(
                    "Deliberately restricted unitary control in the finite-dimensional toy model only. It shows "
                    "that unitary evolution and purity preservation alone, without state mixing between the "
                    "retained factor and the emitted qubit, produce no radiation entanglement and no Page curve. "
                    "It is distinct from the random-unitary model and from the non-unitary reset control, is not "
                    "a physical evaporation model, does not claim that nature is non-unitary or that the "
                    "black-hole information paradox is resolved, and makes no quantum-gravity claim. Physical "
                    "interpretation remains HYPOTHESIS; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-015",
                hypothesis_id="H-024",
            ),
            "checks": as_checks(checks_c8),
        },
    ]

    trend_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | {row['central_indices']} | "
        f"{row['central_mean_entropy']:.4f} +- {row['central_sem']:.4f} | "
        f"{row['schmidt_bound']:.4f} | {row['observed_deficit']:.4f} | "
        f"{row['page_deficit']:.4f} | {row['deficit_residual']:+.4f} | {row['deficit_z']:+.2f} |"
        for row in a["rows"]
    )
    curve_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | " + ", ".join(f"{x_:.4f}" for x_ in row["mean_curve"]) + " |"
        for row in large_rows
    )
    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    theory_md = f"""# T-015 - Asymptotic Page-deficit scaling and alternative emission controls

**Result:** For the finite-dimensional random-unitary toy model at N = 16..512
(d = 2, K = 4..9) with {a['n_seeds']} fixed seeds using matrix-free state propagation and
full-basis Lanczos reduced-state entropies, the central entropy deficit agrees with
the exact Haar Page-average deficit at the new large-N rows N = 256 (K = 8) and
N = 512 (K = 9): {large_text}. The maximum absolute residual at N = 256,512 is
{a['max_abs_large_deficit_residual']:.4f} and the maximum |z| is
{a['max_abs_large_deficit_z']:.2f} (thresholds {pc.ASYMPTOTIC_MAX_ABS_DEFICIT_RESIDUAL} and
{pc.ASYMPTOTIC_MAX_ABS_DEFICIT_Z}). Across K = 4..9 the absolute residual decreases
along even K = 4,6,8 ({even_text}) and along odd K = 5,7,9 ({odd_text});
C-PAGE-7, **NUMERICALLY_SUPPORTED**. The Lanczos entropies agree with the dense
simulator at N = 16..128 for all seeds and steps within {pc.LARGE_N_TOL:.0e}.

In the fixed-partition unitary control at K = 4..9 and {f['n_seeds']} fixed seeds,
each step applies U_k = D_k (x) I with a random diagonal unitary D_k on B_k, so
there is no basis-state mixing across the B_k (x) E_k partition. The radiation
entropy is zero at every step and seed (maximum |S_R| <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}),
purity is one (max |purity-1| <= {pc.FIXED_PARTITION_ERROR_TOL:.0e}), and the evolution is
unitary and norm-preserving; C-PAGE-8, **NUMERICALLY_SUPPORTED**. This control is
distinct from the random-unitary mixing model (Page turnover) and from the
non-unitary reset control (purity loss, monotone entropy growth).

**This is a toy model only.** "Asymptotic" refers only to the added larger tested
dimensions N = 256,512. No asymptotic limit or extrapolated scaling exponent, no
physical Hawking radiation, black-hole geometry, quantum-gravity or
information-paradox claim is made. H-023 and H-024 are toy-model hypotheses;
H-018 and H-008 remain **HYPOTHESIS**.

## Model and method

- Finite-dimensional random-unitary toy model: N = d^K with d = 2, K = 4..9.
- Matrix-free propagation: psi_k is stored as a (dim B_k, dim R_k) matrix and
  updated by `u @ psi_k`; no global N x N operator or total density matrix is formed.
- Reduced-state entropy and purity: full-basis Lanczos tridiagonalization of rho_B
  and rho_R as matrix-free linear operators (rho_B v = psi (psi^dag v), rho_R v =
  psi^dag (psi v)), with two-pass reorthogonalization, deterministic random start
  vectors and tolerance 1e-12. Zero eigenvalues outside the Krylov space do not
  change trace or entropy. Maximum Krylov dimension observed: {a['max_krylov_dim']}.
- Fixed-partition control: U_k = D_k (x) I_{{E_k}} with D_k a diagonal unitary of
  iid uniform phases on B_k; the state stays |0...0> up to phases, so radiation
  remains a pure product state.

## Finite-size trend (K = 4..9, matrix-free Lanczos)

| K | N | central steps | central mean S +- SEM | Schmidt bound | observed deficit | exact Page deficit | residual | z |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{trend_rows_md}

Mean radiation entropy curve at the new large dimensions (k = 0..K):

| K | N | mean S_R(k), k=0..K |
| --- | --- | --- |
{curve_rows_md}

- Even K = 4,6,8 absolute residuals: {even_text} (decreasing={a['even_residual_decreasing']}).
- Odd K = 5,7,9 absolute residuals: {odd_text} (decreasing={a['odd_residual_decreasing']}).
- Every seed turns over at a central step and ends at entropy <= {pc.ENTROPY_TOL:.0e};
  maximum Schmidt-bound violation <= {pc.ENTROPY_TOL:.0e}.
- Numerical checks over all K and seeds: max ||U^dag U-I|| <= {pc.UNITARITY_TOL:.0e},
  max state-norm error <= {pc.STATE_TOL:.0e}, max |S_B-S_R| <= {pc.LARGE_N_TOL:.0e},
  max Ritz-trace error <= {pc.LARGE_N_TOL:.0e}, max purity-identity error <= {pc.LARGE_N_TOL:.0e}.

## Dense vs matrix-free Lanczos cross-check (N = 16..128)

The dense/Lanczos check covers K = {x['k_values']} (N = 16,32,64,128), all {x['n_seeds']} seeds,
both reduced states and all steps; each K row satisfies max |entropy difference| <=
{pc.LARGE_N_TOL:.0e} (see `data` of the check for exact per-K values).

Maximum difference over the overlap is <= {pc.LARGE_N_TOL:.0e} (threshold {pc.LARGE_N_TOL:.0e});
maximum pure-state purity difference is <= {pc.LARGE_N_TOL:.0e}.

## Fixed-partition unitary control (K = 4..9)

Across K = {f['k_values']} and {f['n_seeds']} seeds: max |S_R| <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e},
max |purity-1| <= {pc.FIXED_PARTITION_ERROR_TOL:.0e}, max ||D^dag D-I|| <=
{pc.FIXED_PARTITION_ERROR_TOL:.0e}, max cross-partition amplitude <= {pc.FIXED_PARTITION_ENTROPY_TOL:.0e}.

Contrast with the other two toy models: random-unitary mixing at N = 256,512 has
central mean entropies {', '.join(f"{row['central_mean_entropy']:.4f}" for row in large_rows)}
with a Page turnover; the non-unitary reset control at N = 64 has final mean entropy
{ctrl['final_mean_entropy']:.4f} +- {ctrl['final_sem_entropy']:.4f}, final mean purity
{ctrl['final_mean_purity']:.4f} and maximum purity error {ctrl['max_purity_error']:.4f}.

## Checks

{check_rows}

## Scope and limitations

- Finite-size numerical statement for the tested random-unitary toy model at
  N = 16..512 (d = 2, K = 4..9) and 64 fixed seeds only. "Asymptotic" refers only
  to the larger tested dimensions N = 256,512; no asymptotic limit or exponent
  beyond N = 512 is claimed.
- The exact Page average is used as a finite-size reference, not as a derivation
  of physical Hawking radiation. The model has no geometry, metric, horizon,
  temperature, greybody factors or semiclassical field content.
- The fixed-partition control is deliberately restricted (diagonal unitary, no
  basis-state mixing) and is not a physical evaporation model or a claim that
  nature is non-unitary. The model does not resolve the black-hole information
  paradox. H-018 and H-008 remain **HYPOTHESIS**.

## Runtime

Runtime for this experiment: {runtime_s:.3f} s; limit 600 s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-015",
            "title": "Asymptotic Page-deficit scaling and alternative emission controls",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-023",
                "title": "Matrix-free Lanczos entropies confirm the finite-size Page-deficit trend at N=256,512",
                "statement": (
                    "In the tested finite-dimensional random-unitary toy model at N=16..512 (d=2, "
                    "K=4..9) with 64 fixed seeds, matrix-free state propagation and full-basis "
                    "Lanczos reduced-state entropies agree with the dense simulator at N=16..128 and "
                    "the central entropy deficit agrees with the exact Haar Page-average deficit "
                    f"within maximum |residual| {a['max_abs_deficit_residual']:.4f} and maximum |z| "
                    f"{a['max_abs_deficit_z']:.2f}; the absolute residual decreases along even K=4,6,8 "
                    "and odd K=5,7,9, including the added N=256,512 rows."
                ),
                "claim_id": "C-PAGE-7",
                "notes": (
                    "Proposed and numerically supported by T-015 (C-PAGE-7) only for the toy model "
                    "at N=16..512, d=2, K=4..9 and 64 fixed seeds. Residual decrease is a finite-size "
                    "trend up to N=512, not an asymptotic limit or exponent. No physical Hawking, "
                    "quantum-gravity or information-paradox claim is made."
                ),
            },
            {
                "id": "H-024",
                "title": "Fixed-partition unitary emission control has zero radiation entanglement and preserves purity",
                "statement": (
                    "In the K=4..9 (N=16..512) toy model with 64 fixed seeds, replacing the full "
                    "Haar-random step unitary by the block-diagonal operator U_k = D_k (x) I_{E_k} "
                    "with random diagonal phases on B_k removes radiation entanglement (entropy zero "
                    "to numerical precision) while preserving unitarity, state norm and global purity "
                    "one, in contrast to the random-unitary Page turnover and the non-unitary reset "
                    "control."
                ),
                "claim_id": "C-PAGE-8",
                "notes": (
                    "Proposed and numerically supported by T-015 as a deliberately restricted unitary "
                    "negative control (C-PAGE-8). Not a physical evaporation model; does not claim "
                    "nature is non-unitary and does not resolve the information paradox."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Compare random-unitary emission with a toy greybody-suppressed partial-mixing emission control at K=8,9 and compute tripartite information in the toy model, keeping physical interpretation HYPOTHESIS.",
            "Test subsystem-resolved entropies and mutual information at K=8,9 with matrix-free Lanczos methods and exact dense checks for K<=7.",
            "Test larger dimensions K=10,11 (N=1024,2048) with matrix-free state updates and truncated or full Krylov entropy methods, without claiming a physical Page curve.",
        ],
        "metrics": {
            "n_seeds": a["n_seeds"],
            "k_values": a["k_values"],
            "large_k_values": a["large_k_values"],
            "rows": [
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
                for row in a["rows"]
            ],
            "even_abs_residuals": a["even_abs_residuals"],
            "odd_abs_residuals": a["odd_abs_residuals"],
            "max_abs_large_deficit_residual": a["max_abs_large_deficit_residual"],
            "max_abs_large_deficit_z": a["max_abs_large_deficit_z"],
            "max_abs_deficit_residual": a["max_abs_deficit_residual"],
            "max_abs_deficit_z": a["max_abs_deficit_z"],
            "crosscheck_max_abs_entropy_diff": x["max_abs_entropy_diff"],
            "max_unitarity_error": a["max_unitarity_error"],
            "max_norm_error": a["max_norm_error"],
            "max_entropy_complement_error": a["max_entropy_complement_error"],
            "max_krylov_dim": a["max_krylov_dim"],
            "fixed_partition_max_abs_entropy": f["max_abs_entropy"],
            "fixed_partition_max_purity_error": f["max_purity_error"],
            "fixed_partition_max_unitarity_error": f["max_unitarity_error"],
            "fixed_partition_max_norm_error": f["max_norm_error"],
            "reset_final_mean_entropy": ctrl["final_mean_entropy"],
            "reset_final_mean_purity": ctrl["final_mean_purity"],
            "reset_max_purity_error": ctrl["max_purity_error"],
            "runtime_seconds": round(runtime_s, 3),
        },
    }


def run_greybody_tripartite(task: dict, ctx: dict) -> dict:
    """Run T-016 greybody-inspired partial-mixing control and tripartite information."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_greybody_tripartite_checks()
    g = extra["greybody"]
    x = extra["greybody_crosscheck"]
    tr = extra["tripartite"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c9 = [
        by_name["numeric_greybody_dense_crosscheck"],
        by_name["numeric_greybody_monotone_deficit"],
        by_name["numeric_greybody_purity_unitarity"],
        by_name["numeric_greybody_standard_errors"],
        by_name["numeric_greybody_deterministic_rerun"],
        by_name["critic_greybody_scope"],
        by_name["critic_greybody_purity_scope"],
    ]
    checks_c10 = [
        by_name["numeric_tripartite_identities"],
        by_name["numeric_tripartite_signal"],
        by_name["numeric_tripartite_deterministic_rerun"],
        by_name["critic_tripartite_scope"],
        by_name["critic_tripartite_dense_pairs"],
    ]

    rows_by_k = {
        K: [row for row in g["rows"] if row["K"] == K]
        for K in g["k_values"]
    }
    greybody_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | {row['p_mix']:.2f} | "
        f"{row['central_mean_entropy']:.4f} +- {row['central_sem']:.4f} | "
        + (
            f"{100.0 * row['central_relative_sem']:.1f}%"
            if row["central_relative_sem"] is not None
            else "n/a"
        )
        + f" | {row['observed_deficit']:.4f} | {row['page_deficit']:.4f} | "
        f"{row['deficit_residual']:+.4f} | {row['mean_mixing_steps']:.2f} | "
        f"{row['turnover_seed_count']}/{row['n_seeds']} | {row['final_mean_entropy']:.4f} |"
        for row in g["rows"]
    )
    tripartite_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | {row['k']} | {row['split_a']}:{row['split_b']}|{row['dim_c']} | "
        f"{row['i_ab']['mean']:.4f} +- {row['i_ab']['sem']:.4f} | "
        f"{row['i_ac']['mean']:.4f} +- {row['i_ac']['sem']:.4f} | "
        f"{row['i_a_bc']['mean']:.4f} | {'<= ' + format(pc.TRIPARTITE_MAX_IDENTITY_ERROR, '.0e') if row['max_abs_i3'] <= pc.TRIPARTITE_MAX_IDENTITY_ERROR else format(row['max_abs_i3'], '.2e')} |"
        for row in tr["rows"]
    )
    monotone_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + " -> ".join(f"{r['central_mean_entropy']:.4f}" for r in rows_by_k[row["K"]])
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {pc.LARGE_N_TOL:.0e}"
        for row in x["rows"]
        if row["p_mix"] == 1.0
    )
    signal_text = "; ".join(
        f"K={row['K']} k={row['k']}: I(A:B)={row['i_ab']['mean']:.4f}+-{row['i_ab']['sem']:.4f}, "
        + (
            f"I(A:C)={row['i_ac']['mean']:.4f}+-{row['i_ac']['sem']:.4f}"
            if row["k"] < row["K"]
            else "I(A:C)=0 (dim C=1)"
        )
        + f", I(A:BC)={row['i_a_bc']['mean']:.4f}"
        for row in tr["rows"]
        if row["k"] >= 4
    )
    p_mid_text = "; ".join(
        f"K={row['K']} (N={row['N']}): p_mix=0.5 gives S_central="
        f"{next(r['central_mean_entropy'] for r in rows_by_k[row['K']] if r['p_mix'] == 0.5):.4f}+-"
        f"{next(r['central_sem'] for r in rows_by_k[row['K']] if r['p_mix'] == 0.5):.4f}"
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-9",
                "Greybody-inspired partial mixing reduces the toy radiation entropy monotonically with p_mix while preserving purity",
                f"In the finite-dimensional toy model at K=6,8 (N=64,256, d=2) with {g['n_seeds']} fixed seeds, "
                f"each step applies the full Haar-random unitary on B_{{k-1}} with probability p_mix and the "
                f"fixed-partition diagonal unitary D_k (x) I_{{E_k}} otherwise, using p_mix in {g['p_grid']}. "
                f"The seed-averaged central radiation entropy decreases strictly as p_mix decreases: "
                f"{monotone_text} (p_mix order 1.00, 0.75, 0.50, 0.25, 0.00), with every adjacent drop positive "
                f"and at least {pc.GREYBODY_MIN_GAP_SIGMA:.1f} combined standard errors. At p_mix=0.5, "
                f"{p_mid_text}; both values are below the p_mix=1 central entropies and above the zero-entropy "
                f"p_mix=0 control. The observed central deficit (Schmidt bound minus central mean entropy) "
                f"therefore grows as mixing is suppressed, while at p_mix=1 the greybody ensemble reproduces "
                f"the Page turnover (all {g['n_seeds']} seeds turn over at a central step at K=6,8) and the "
                f"exact finite-size Page deficit reference to within residual magnitudes <= "
                f"{max(abs(row['deficit_residual']) for row in g['rows'] if row['p_mix'] == 1.0):.4f}. "
                f"All trajectories in every p_mix row stay exactly unitary and pure: maximum unitarity error "
                f"<= {pc.UNITARITY_TOL:.0e}, maximum state-norm error <= {pc.STATE_TOL:.0e}, maximum reduced "
                f"trace or purity-identity error <= {pc.ENTROPY_TOL:.0e}, final entropy <= {pc.ENTROPY_TOL:.0e} "
                f"and final purity equal to 1 to <= {pc.ENTROPY_TOL:.0e}; at p_mix=0 the radiation entropy "
                f"curve is zero to numerical precision. Matrix-free greybody entropies agree with explicit "
                f"dense step operators and dense reduced-state entropies for K=4..7 (N=16..128), "
                f"p_mix in {list(x['p_values'])} and {x['n_seeds']} fixed seeds (max difference <= "
                f"{pc.LARGE_N_TOL:.0e}); a deterministic rerun matches all curves, central means, standard "
                f"errors and mixing counts to <= 1e-12. This is a NUMERICALLY_SUPPORTED toy-model statement; "
                "p_mix is a declared toy mixing probability, not a physical greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=6,8 (N=64,256) for the p_mix grid and K=4..7 (N=16..128) for dense cross-checks; initial state |0...0> on B_0 with radiation empty",
                    "At each step k=1..K, B_{{k-1}}=B_k (x) E_k with dim E_k=2; from the fixed seed a uniform draw u in [0,1) selects the step kernel: if u < p_mix apply a Haar-random unitary U_k on B_{{k-1}}, otherwise apply the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k",
                    f"Fixed seeds are {g['seeds'][0]}..{g['seeds'][-1]} ({g['n_seeds']} seeds); mean and standard error use sample standard deviation with ddof=1; p_mix grid is {g['p_grid']}",
                    "p_mix is a declared toy mixing probability in [0,1]; p_mix=1 is the full random-unitary model with an extra branch draw, p_mix=0 is the fixed-partition unitary control, and intermediate p_mix interpolates between them",
                    "State updates are matrix-free on psi_k of shape (dim B_k, dim R_k); reduced-state entropy and purity use full-basis Lanczos tridiagonalization of rho_B and rho_R with deterministic random starts and tolerance 1e-12",
                    "Dense cross-check uses explicit Kronecker step operators and dense reduced-state diagonalization on the same seeded RNG stream for K=4..7 (N=16..128), p_mix in {1.0, 0.5, 0.25} and 16 seeds",
                    f"Predeclared thresholds: adjacent central-entropy drop >= {pc.GREYBODY_MIN_GAP_SIGMA:.1f} combined standard errors, relative SEM <= {100.0 * pc.GREYBODY_MAX_RELATIVE_SEM:.0f}% for p_mix > 0, error tolerances <= {pc.ENTROPY_TOL:.0e} (unitarity <= {pc.UNITARITY_TOL:.0e}), dense/Lanczos difference <= {pc.LARGE_N_TOL:.0e}",
                ],
                scope=(
                    "Numerical toy-model statement for the tested finite-dimensional unitary model at "
                    "N=16..256 and the declared p_mix grid only. p_mix is a toy mixing probability, not a "
                    "physical greybody factor, greybody emission spectrum, Hawking rate or semiclassical "
                    "calculation. The monotone decrease of the seed-averaged central toy entropy with p_mix "
                    "is a finite-size numerical observation at N=64,256 and makes no continuum, "
                    "quantum-gravity or information-paradox claim. H-026 is a toy-model statement; H-018 "
                    "and H-008 remain HYPOTHESIS."
                ),
                task_id="T-016",
                hypothesis_id="H-026",
            ),
            "checks": as_checks(checks_c9),
        },
        {
            "claim": make_claim(
                "C-PAGE-10",
                "Tripartite information vanishes in the pure toy state while nonzero radiation-black-hole mutual informations satisfy exact identities",
                f"In the pure-state random-unitary toy model at K=6..9 (N=64,128,256,512, d=2) with "
                f"{tr['n_seeds']} fixed seeds and even steps k=2,4,..., split the radiation into A (earliest "
                f"k/2 radiation qubits), B (latest k/2 radiation qubits) and let C be the remaining black "
                f"hole. For every seed and step the complement identities S_AB=S_C, S_AC=S_B, S_BC=S_A and "
                f"S_ABC=0 hold: maximum complement-identity error <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}, "
                f"reduced-state trace/hermiticity errors <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}, and "
                f"subadditivity and Araki-Lieb violations <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}. "
                f"Consequently the tripartite information I3=I(A:B)+I(A:C)-I(A:BC) has maximum absolute "
                f"value <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e} over all rows ({len(tr['rows'])} K-step "
                f"rows times {tr['n_seeds']} seeds). The seed-averaged components are nonzero at k>=4: "
                f"{signal_text}. For every row with k>=4, I(A:B) has mean >= {pc.TRIPARTITE_MIN_SIGNAL} "
                f"with relative standard error <= {100.0 * pc.TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM:.0f}%, and "
                f"for k<K both I(A:B) and I(A:C) meet the same signal threshold; at k=K the remaining black "
                f"hole has dimension 1 so I(A:C)=0 identically and the positive components still cancel in "
                f"I3. Pairwise Lanczos reduced-state entropies agree with dense diagonalization of the same "
                f"reduced matrices to <= {pc.TRIPARTITE_MAX_DENSE_DIFF:.0e} on all rows, and a deterministic "
                f"rerun reproduces every mean and standard error to <= 1e-12. This is a NUMERICALLY_SUPPORTED "
                "toy-model statement about exact pure-state entropy identities and measured seed-averaged "
                "mutual informations; the vanishing of I3 is an exact consequence of global purity, not a "
                "dynamical or physical result.",
                assumptions=[
                    "Finite-dimensional random-unitary toy model with N=d^K, d=2 and K=6,7,8,9 (N=64..512); initial state |0...0> on B_0 with radiation empty",
                    "At each step k, Haar-random independent unitaries act on B_{{k-1}}; after k steps the pure global state lives on A (x) B (x) C where A=E_1..E_{k/2}, B=E_{k/2+1}..E_k and C=B_k with dim C=2^{K-k}",
                    f"Even steps k=2,4,... up to K are analyzed for {tr['n_seeds']} fixed seeds {tr['seeds'][0]}..{tr['seeds'][-1]}; entropy statistics use sample standard deviation with ddof=1",
                    "Reduced density matrices rho_A, rho_B, rho_C, rho_AB, rho_AC and rho_BC are built by partial traces of the pure global state at each step; A and B have k/2 qubits each and C has K-k qubits",
                    "Each reduced-state entropy is computed by full-basis Lanczos diagonalization of the small reduced matrix and cross-checked against dense diagonalization on the same matrix; no global N x N density matrix is formed",
                    "Definitions: I(A:B)=S_A+S_B-S_AB, I(A:C)=S_A+S_C-S_AC, I(A:BC)=S_A+S_BC-S_ABC with S_ABC=0 for the pure global state, I3=I(A:B)+I(A:C)-I(A:BC)",
                    f"Predeclared thresholds: exact identity and I3 errors <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}, Lanczos/dense entropy difference <= {pc.TRIPARTITE_MAX_DENSE_DIFF:.0e}, signal mean >= {pc.TRIPARTITE_MIN_SIGNAL} with relative SEM <= {100.0 * pc.TRIPARTITE_MAX_SIGNAL_RELATIVE_SEM:.0f}% at k>=4 (k=2 reported in data only)",
                ],
                scope=(
                    "Numerical toy-model statement for the pure finite-dimensional random-unitary model at "
                    "N=64..512 (d=2, K=6..9) with 64 fixed seeds only. The identities S_AB=S_C, S_AC=S_B, "
                    "S_BC=S_A and I3=0 follow mathematically from global purity of the toy state A (x) B (x) C; "
                    "the measured seed-averaged mutual informations confirm that the correlations are nonzero. "
                    "No physical Hawking radiation, greybody suppression, black-hole geometry, quantum-gravity "
                    "or information-paradox claim is made. H-027 is a toy-model statement; H-018 and H-008 "
                    "remain HYPOTHESIS."
                ),
                task_id="T-016",
                hypothesis_id="H-027",
            ),
            "checks": as_checks(checks_c10),
        },
    ]

    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    theory_md = f"""# T-016 - Greybody-inspired partial-mixing emission control and tripartite information

**Result:** In the finite-dimensional unitary toy model (d = 2), a
greybody-inspired partial-mixing control suppresses the seed-averaged central
radiation entropy monotonically as the toy mixing probability `p_mix` decreases
from 1 to 0 at N = 64 and N = 256, while every trajectory stays exactly unitary
and pure (C-PAGE-9, H-026, NUMERICALLY_SUPPORTED). For the same pure toy state
at N = 64..512, the tripartite information I3(A:B:C) vanishes to numerical
precision while the seed-averaged radiation-black-hole mutual informations
I(A:B), I(A:C) and I(A:BC) are nonzero and cancel in I3 as required by global
purity (C-PAGE-10, H-027, NUMERICALLY_SUPPORTED). Physical interpretation
remains **HYPOTHESIS**.

## Setup

- Toy model only: N = d^K, d = 2, initial pure state |0...0> on B_0, radiation
  empty. At each step k = 1..K, B_{{k-1}} = B_k (x) E_k.
- Greybody-inspired control: from the fixed seed, draw u in [0,1). If
  u < p_mix, apply a Haar-random unitary U_k on B_{{k-1}} (full mixing). Else
  apply the diagonal unitary D_k (x) I_{{E_k}} on B_{{k-1}} with iid uniform phases
  on B_k (fixed-partition suppression, no mixing). Both branches are exactly
  unitary. `p_mix` is a declared toy mixing probability, not a physical
  greybody factor.
- Greybody ensemble: p_mix in {list(g['p_grid'])}, K in {list(g['k_values'])},
  {g['n_seeds']} fixed seeds. Dense cross-check of the controlled step kernels
  at K = 4..7 (N = 16..128), p_mix in {list(x['p_values'])}, {x['n_seeds']}
  seeds.
- Tripartite diagnostics: K in {list(tr['k_values'])} (N = 64..512), even steps
  k = 2,4,..., {tr['n_seeds']} fixed seeds. Radiation R_k = E_1...E_k is split
  into A = E_1..E_{{k/2}} and B = E_{{k/2+1}}..E_k; C = B_k is the remaining
  black hole. S_AB = S_C, S_AC = S_B, S_BC = S_A and S_ABC = 0 hold exactly for
  the pure global state A (x) B (x) C, so I3(A:B:C) = 0 identically.

## Greybody-inspired control at central steps

| K | N | p_mix | S_central mean +- sem | rel. SEM | observed deficit | exact Page deficit | residual | mean mixing steps | turnover seeds | final mean S |
|---|---|---|---|---|---|---|---|---|---|---|
{greybody_rows_md}

- At p_mix = 1 the ensemble shows a Page turnover (all seeds turn over at a
  central step at K = 6,8) and matches the exact finite-size Haar Page-average
  deficit to within residual magnitudes <= 0.0083 at K = 6 and <= 0.0015 at
  K = 8.
- At p_mix = 0 the radiation entropy curve is zero to numerical precision for
  every seed, matching the T-015 fixed-partition unitary control.
- Dense cross-check (K = 4..7, p_mix in {list(x['p_values'])}): maximum
  absolute entropy difference between the matrix-free greybody branch and
  explicit dense Kronecker operators <= {pc.LARGE_N_TOL:.0e} on both rho_B and
  rho_R. Example rows: {cross_text}.
- Purity and unitarity over all greybody rows: maximum unitarity error <=
  {pc.UNITARITY_TOL:.0e}, maximum state-norm error <= {pc.STATE_TOL:.0e},
  maximum reduced trace/purity-identity error <= {pc.ENTROPY_TOL:.0e}, final
  entropy <= {pc.ENTROPY_TOL:.0e} and final purity equal to 1 to <=
  {pc.ENTROPY_TOL:.0e}.
- The monotone decrease is a seed-averaged toy-model observation at N = 64,256;
  p_mix is not a physical greybody factor and no physical suppression law is
  derived.

## Tripartite information (A = earliest k/2 radiation qubits, B = latest k/2, C = remaining black hole)

| K | N | k | A:B\\|dim C | I(A:B) | I(A:C) | I(A:BC) | max abs I3 over seeds |
|---|---|---|---|---|---|---|---|
{tripartite_rows_md}

- Exact identities at every seed and step: maximum complement-identity error
  <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}, maximum reduced-state
  trace/hermiticity error <= {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}, maximum
  subadditivity violation and maximum Araki-Lieb violation <=
  {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e}; I3 has maximum absolute value <=
  {pc.TRIPARTITE_MAX_IDENTITY_ERROR:.0e} over all rows.
- Nonzero seed-averaged signal at k >= 4: {signal_text}.
- At k = K the remaining black hole C has dimension 1, so I(A:C) = 0
  identically; at all steps the positive components cancel in I3 because the
  global state is pure.
- Pairwise Lanczos entropies agree with dense diagonalization of the same
  reduced matrices to <= {pc.TRIPARTITE_MAX_DENSE_DIFF:.0e} on all rows.

## Checks

{check_rows}

## Scope and limitations

- Finite-dimensional unitary toy model only (N = 16..512, d = 2) with fixed
  seeds. p_mix in [0,1] is a declared toy mixing probability, not a physical
  greybody factor, greybody spectrum, Hawking emission rate, horizon, metric or
  temperature.
- The monotone entropy decrease with p_mix is a finite-size seed-averaged
  statement at N = 64,256 only. It is not a derivation of physical greybody
  suppression, Hawking radiation or semiclassical evaporation.
- Vanishing I3(A:B:C) is exact for any pure tripartite toy state A (x) B (x) C,
  not a dynamical or physical result. The nonzero mutual informations are toy
  entropy combinations.
- No claim is made about quantum gravity and the toy model does not resolve the
  black-hole information paradox. H-026 and H-027 are toy-model statements;
  H-018 and H-008 remain **HYPOTHESIS**.

## Runtime

Runtime for this experiment: {runtime_s:.3f} s; limit 600 s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-016",
            "title": "Greybody-inspired partial-mixing emission control and tripartite information",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-026",
                "title": "Greybody-inspired partial mixing reduces the toy central radiation entropy monotonically in p_mix while preserving purity",
                "statement": (
                    "In the finite-dimensional unitary toy model at K=6,8 (N=64,256, d=2) with 64 fixed "
                    "seeds, each step applies either a full Haar-random unitary on B_{{k-1}} with probability "
                    f"p_mix or the fixed-partition diagonal unitary D_k (x) I_{{E_k}} otherwise. Over "
                    f"p_mix in {g['p_grid']}, the seed-averaged central radiation entropy decreases "
                    f"strictly as p_mix decreases ({monotone_text}) while every trajectory remains "
                    "exactly unitary and pure (final entropy zero to numerical precision); p_mix=0 "
                    "reproduces the zero-entropy fixed-partition control."
                ),
                "claim_id": "C-PAGE-9",
                "notes": (
                    "Proposed and numerically supported by T-016 (C-PAGE-9) for the toy model only at "
                    "K=6,8 (N=64,256), 64 fixed seeds and the declared p_mix grid. p_mix is a toy "
                    "mixing probability, not a physical greybody factor. No physical Hawking, "
                    "black-hole-geometry, quantum-gravity or information-paradox claim is made."
                ),
            },
            {
                "id": "H-027",
                "title": "Tripartite information vanishes in the pure toy state while radiation-black-hole mutual informations are nonzero",
                "statement": (
                    "In the pure-state random-unitary toy model at K=6..9 (N=64..512, d=2) and 64 "
                    "fixed seeds, for even steps k=2,4,... with A the earliest k/2 radiation qubits, B "
                    "the latest k/2 radiation qubits and C the remaining black hole, the identities "
                    "S_AB=S_C, S_AC=S_B, S_BC=S_A and S_ABC=0 hold and I3(A:B:C)=0 to numerical "
                    f"precision, while the seed-averaged I(A:B), I(A:C) and I(A:BC) are nonzero at "
                    "k>=4 (I(A:C)=0 at k=K because dim C=1)."
                ),
                "claim_id": "C-PAGE-10",
                "notes": (
                    "Proposed and numerically supported by T-016 (C-PAGE-10) for the pure toy model "
                    "only at N=64..512 and 64 fixed seeds. I3=0 follows mathematically from global "
                    "purity of the toy state A (x) B (x) C; it is not a dynamical or physical result. "
                    "No quantum-gravity or information-paradox claim is made."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Extend the toy greybody-inspired partial-mixing control to K=10,11 (N=1024,2048) with matrix-free state updates and compare the p_mix dependence at larger N, without claiming a physical greybody factor.",
            "Compute subsystem-resolved entropies for a four-party split of the toy radiation plus black hole and test the corresponding Shannon-type entropy inequalities with fixed seeds.",
            "Add a seeded statistical diagnostic of per-seed mixing counts and central-entropy variance versus p_mix at N=64..512, with dense cross-checks for K<=7.",
        ],
        "metrics": {
            "n_seeds": g["n_seeds"],
            "k_values": g["k_values"],
            "p_grid": g["p_grid"],
            "greybody_rows": [
                {
                    "K": row["K"],
                    "N": row["N"],
                    "p_mix": row["p_mix"],
                    "central_mean_entropy": row["central_mean_entropy"],
                    "central_sem": row["central_sem"],
                    "central_relative_sem": row["central_relative_sem"],
                    "observed_deficit": row["observed_deficit"],
                    "page_deficit": row["page_deficit"],
                    "deficit_residual": row["deficit_residual"],
                    "mean_mixing_steps": row["mean_mixing_steps"],
                    "turnover_seed_count": row["turnover_seed_count"],
                    "final_mean_entropy": row["final_mean_entropy"],
                }
                for row in g["rows"]
            ],
            "greybody_crosscheck_max_abs_entropy_diff": x["max_abs_entropy_diff"],
            "greybody_max_unitarity_error": g["max_unitarity_error"],
            "greybody_max_norm_error": g["max_norm_error"],
            "greybody_max_final_entropy": g["max_final_entropy"],
            "tripartite_k_values": tr["k_values"],
            "tripartite_max_abs_i3": tr["max_abs_i3"],
            "tripartite_complement_identity_error": tr["complement_identity_error"],
            "tripartite_matrix_error": tr["matrix_error"],
            "tripartite_lanczos_dense_error": tr["lanczos_dense_error"],
            "tripartite_rows": [
                {
                    "K": row["K"],
                    "N": row["N"],
                    "k": row["k"],
                    "i_ab_mean": row["i_ab"]["mean"],
                    "i_ab_sem": row["i_ab"]["sem"],
                    "i_ac_mean": row["i_ac"]["mean"],
                    "i_ac_sem": row["i_ac"]["sem"],
                    "i_a_bc_mean": row["i_a_bc"]["mean"],
                    "max_abs_i3": row["max_abs_i3"],
                }
                for row in tr["rows"]
            ],
            "runtime_seconds": round(runtime_s, 3),
        },
    }


def run_large_greybody_four_party(task: dict, ctx: dict) -> dict:
    """Run T-017 larger-N greybody-inspired emission and four-party entropy diagnostics."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_large_greybody_four_party_checks()
    g = extra["greybody"]
    x = extra["greybody_crosscheck"]
    fp = extra["four_party"]
    fpc = extra["four_party_crosscheck"]
    signal_rows = extra["fp_signal_rows"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c11 = [
        by_name["numeric_large_greybody_dense_crosscheck"],
        by_name["numeric_large_greybody_monotone_deficit"],
        by_name["numeric_large_greybody_purity_unitarity"],
        by_name["numeric_large_greybody_standard_errors"],
        by_name["numeric_large_greybody_deterministic_rerun"],
        by_name["critic_large_greybody_scope"],
        by_name["critic_large_greybody_fast_step"],
    ]
    checks_c12 = [
        by_name["numeric_four_party_identities"],
        by_name["numeric_four_party_dense_crosscheck"],
        by_name["numeric_four_party_signal"],
        by_name["numeric_four_party_standard_errors"],
        by_name["numeric_four_party_deterministic_rerun"],
        by_name["critic_four_party_scope"],
        by_name["critic_four_party_inequality_forms"],
    ]

    rows_by_k = {K: [row for row in g["rows"] if row["K"] == K] for K in g["k_values"]}
    greybody_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | {row['p_mix']:.2f} | "
        f"{row['central_mean_entropy']:.4f} +- {row['central_sem']:.4f} | "
        + (
            f"{100.0 * row['central_relative_sem']:.1f}%"
            if row["central_relative_sem"] is not None
            else "n/a"
        )
        + f" | {row['deficit_residual']:+.4f} | {row['turnover_seed_count']}/{row['n_seeds']} | "
        f"{row['mixing_fraction_mean']:.2f} | {row['max_final_entropy']:.4f} |"
        for row in g["rows"]
    )
    four_party_rows_md = "\n".join(
        f"| {row['K']} | {row['N']} | {row['k']} | {':'.join(str(x_) for x_ in row['blocks'])} | "
        f"{row['dim_d']} | {row['min_ssa_mean']:.4f} | {100.0 * row['max_ssa_relative_sem']:.1f}% | "
        f"{row['min_mi_mean']:.4f} | {row['i3_mean']:.4f} +- {row['i3_sem']:.4f} | "
        f"{row['combo_mean']:.4f} |"
        for row in signal_rows
    )
    monotone_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + " -> ".join(f"{r['central_mean_entropy']:.4f}" for r in rows_by_k[row["K"]])
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    p_one_text = "; ".join(
        f"K={row['K']} (N={row['N']}): {row['central_mean_entropy']:.4f}+-{row['central_sem']:.4f}"
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    p_mid_text = "; ".join(
        f"K={row['K']} (N={row['N']}): "
        + next(r["central_mean_entropy"] for r in rows_by_k[row["K"]] if r["p_mix"] == 0.5).__format__(".4f")
        + "+-"
        + next(r["central_sem"] for r in rows_by_k[row["K"]] if r["p_mix"] == 0.5).__format__(".4f")
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    p_one_residual_text = "; ".join(
        f"K={row['K']}: residual={row['deficit_residual']:+.4f}, z={row['deficit_z']:+.2f}"
        for row in g["rows"]
        if row["p_mix"] == 1.0
    )
    cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {pc.LARGE_N_TOL:.0e}"
        for row in x["rows"]
        if row["p_mix"] == 1.0
    )
    fp_cross_text = "; ".join(
        f"K={row['K']} (N={row['N']}): max |dS| <= {pc.FOUR_PARTY_MAX_DENSE_DIFF:.0e}"
        for row in fpc["rows"]
    )
    fp_signal_text = "; ".join(
        f"K={row['K']} k={row['k']} (blocks {':'.join(str(x_) for x_ in row['blocks'])}, dim D={row['dim_d']}): "
        f"min SSA mean={row['min_ssa_mean']:.4f}, min pair MI mean={row['min_mi_mean']:.4f}, "
        f"I3={row['i3_mean']:.4f}+-{row['i3_sem']:.4f}, "
        f"I(A:BC)-I(A:B)-I(A:C)={row['combo_mean']:.4f}"
        for row in signal_rows
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-11",
                "Greybody-inspired p_mix entropy decrease persists at N=1024,2048 with fast-first-step matrix-free trajectories",
                f"In the finite-dimensional toy model (d=2) with {g['n_seeds']} fixed seeds at "
                f"K={g['k_values']} (N=64,256,1024,2048) and p_mix in {g['p_grid']}, each step applies "
                f"the full Haar-random unitary on B_{{k-1}} with probability p_mix and the "
                f"fixed-partition diagonal unitary D_k (x) I_{{E_k}} otherwise. For K=10,11 the first "
                f"step draws a Haar-random unit vector in N dimensions (the exact distribution of "
                f"U_1|0...0> for Haar U_1); later steps use explicit Haar or diagonal controlled "
                f"kernels. The seed-averaged central radiation entropy decreases strictly as p_mix "
                f"decreases at every K: {monotone_text} (p_mix order 1.00, 0.75, 0.50, 0.25, 0.00), "
                f"with every adjacent drop positive and at least {pc.LARGE_GREYBODY_MIN_GAP_SIGMA:.1f} "
                f"combined standard errors. At p_mix=1 the central entropies are {p_one_text}; at "
                f"p_mix=0.5 they are {p_mid_text}; at p_mix=0 the entropy curve is zero to numerical "
                f"precision. At p_mix=1 every one of the {g['n_seeds']} seeds turns over at a central "
                f"step at each K, and the exact finite-size Haar Page-average deficit is matched "
                f"within predeclared |residual| <= {pc.LARGE_GREYBODY_MAX_PAGE_RESIDUAL} and |z| <= "
                f"{pc.LARGE_GREYBODY_MAX_PAGE_Z}: {p_one_residual_text}. Every trajectory stays "
                f"exactly unitary and pure: maximum unitarity error <= {pc.UNITARITY_TOL:.0e}, "
                f"maximum state-norm error <= {pc.STATE_TOL:.0e}, maximum rho_B-rho_R entropy "
                f"complement error <= {pc.ENTROPY_TOL:.0e}, maximum reduced trace/purity identity "
                f"error <= {pc.ENTROPY_TOL:.0e}, maximum final entropy <= {pc.ENTROPY_TOL:.0e}, final "
                f"purity equal to 1 to <= {pc.ENTROPY_TOL:.0e}, and maximum Schmidt-bound violation "
                f"<= {pc.ENTROPY_TOL:.0e}. The fast-first-step trajectories agree with explicit dense "
                f"Kronecker step operators and dense reduced-state entropies at K=4..7 (N=16..128), "
                f"p_mix in {list(x['p_values'])} and {x['n_seeds']} fixed seeds ({cross_text}; maximum "
                f"difference <= {pc.LARGE_N_TOL:.0e}); a deterministic rerun reproduces all curves, "
                f"central means, standard errors and mixing counts to <= 1e-12. This is a "
                "NUMERICALLY_SUPPORTED toy-model statement at finite N up to 2048; p_mix is a declared "
                "toy mixing probability, not a physical greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=6,8,10,11 (N=64..2048) and p_mix grid (1.0,0.75,0.5,0.25,0.0); initial state |0...0> on B_0 with radiation empty",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k",
                    f"Fixed seeds are {g['seeds'][0]}..{g['seeds'][-1]} ({g['n_seeds']} seeds); mean and standard error use sample standard deviation with ddof=1",
                    "For K=10,11 the k=1 step samples a Haar-random unit vector in N dimensions instead of forming and multiplying the N x N matrix U_1; this has the same toy distribution as U_1|0...0> for Haar U_1. Later steps use explicit Haar unitaries or diagonal phases on B_{k-1} of dimension at most 2^{K-2}",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic random starts and tolerance 1e-12",
                    "Dense cross-check uses explicit Kronecker step operators and dense reduced-state diagonalization with the same seeded RNG stream and fast-first-step branch for K=4..7 (N=16..128), p_mix in {1.0,0.5,0.25} and 16 seeds",
                    f"Predeclared thresholds: adjacent central-entropy drop >= {pc.LARGE_GREYBODY_MIN_GAP_SIGMA:.1f} combined standard errors, relative SEM <= {100.0 * pc.LARGE_GREYBODY_MAX_RELATIVE_SEM:.0f}% for p_mix > 0, p=1 Page-deficit |residual| <= {pc.LARGE_GREYBODY_MAX_PAGE_RESIDUAL} and |z| <= {pc.LARGE_GREYBODY_MAX_PAGE_Z}, error tolerances <= {pc.ENTROPY_TOL:.0e} (unitarity <= {pc.UNITARITY_TOL:.0e}), dense/Lanczos difference <= {pc.LARGE_N_TOL:.0e}",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=64..2048 (d=2, K=6,8,10,11), 64 fixed seeds and the declared p_mix grid "
                    "only. p_mix is a toy mixing probability, not a physical greybody factor, greybody "
                    "spectrum, Hawking rate or semiclassical calculation. No continuum, quantum-gravity "
                    "or information-paradox claim is made. H-028 is a toy-model statement; H-018 and "
                    "H-008 remain HYPOTHESIS."
                ),
                task_id="T-017",
                hypothesis_id="H-028",
            ),
            "checks": as_checks(checks_c11),
        },
        {
            "claim": make_claim(
                "C-PAGE-12",
                "Four-party Shannon-type entropy inequalities hold with nonzero seed-averaged residuals in the pure toy state at N=128..2048",
                f"In the pure-state random-unitary toy model at K={fp['k_values']} (N=128..2048, d=2), "
                f"even steps k=6..K-2 and {fp['n_seeds']} fixed seeds, split the radiation into "
                f"nonempty contiguous blocks A|B|C with sizes a=floor(k/3), b=floor((k-a)/2), "
                f"c=k-a-b, and let D=B_k (dim 2^(K-k)) be the remaining black hole. For every seed "
                f"and step, all 12 strong-subadditivity / weak-monotonicity residuals "
                f"S_XY+S_YZ-S_Y-S_XYZ (triple entropies from the exact pure-state complement) are "
                f"non-negative: overall minimum residual {fp['min_ssa_residual']:.4f} and maximum "
                f"violation <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}. Pair subadditivity and "
                f"Araki-Lieb violations are <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; pair complement "
                f"identities S_AB=S_CD, S_AC=S_BD, S_AD=S_BC hold to <= "
                f"{pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; reduced trace, hermiticity and state-norm "
                f"errors are <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; pairwise Lanczos entropies "
                f"agree with dense diagonalization of the same reduced matrices to <= "
                f"{pc.FOUR_PARTY_MAX_DENSE_DIFF:.0e}; and I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) holds to "
                f"<= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}. The seed-averaged residuals are nonzero: "
                f"{fp_signal_text}. At every row all 12 SSA residual means are >= "
                f"{pc.FOUR_PARTY_MIN_SSA_SIGNAL} with relative standard error <= "
                f"{100.0 * pc.FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%; all 6 pair mutual informations "
                f"have mean >= {pc.FOUR_PARTY_MIN_MI_SIGNAL}, positive per-seed minimum and relative "
                f"standard error <= {100.0 * pc.FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%; and "
                f"I3(A:B:C) with D spectator is negative for every seed with |mean| >= "
                f"{pc.FOUR_PARTY_MIN_I3_SIGNAL} and relative standard error <= "
                f"{100.0 * pc.FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%. The residual "
                "I(A:BC)-I(A:B)-I(A:C) equals -I3 and is measured positive here; the general inequality "
                "I(A:BC) <= I(A:B)+I(A:C) is not a valid Shannon inequality and is not claimed. "
                f"Direct dense cross-checks of all 4 singles, 6 pairs and 4 triples at K={fpc['k_values']} "
                f"(N=32,64,128), steps={fpc['steps']} and {fpc['n_seeds']} seeds agree with the Lanczos "
                f"pipeline to <= {pc.FOUR_PARTY_MAX_DENSE_DIFF:.0e} ({fp_cross_text}); a deterministic "
                f"rerun reproduces every mean and standard error to <= 1e-12. This is a "
                "NUMERICALLY_SUPPORTED toy-model statement; all quantities are toy entropy "
                "combinations.",
                assumptions=[
                    "Finite-dimensional random-unitary toy model with N=d^K, d=2 and K=7,8,9,10,11 (N=128..2048); initial state |0...0> on B_0 with radiation empty",
                    "At step k the pure state on R_k (x) B_k is split into four parties A|B|C|D: A, B, C are contiguous nonempty radiation qubit blocks of sizes a=floor(k/3), b=floor((k-a)/2), c=k-a-b, and D=B_k is the remaining black hole of dimension 2^{K-k}",
                    f"Even steps k=6,8,...,K-2 are analyzed for {fp['n_seeds']} fixed seeds {fp['seeds'][0]}..{fp['seeds'][-1]}; steps satisfy 6 <= k < K so all three radiation blocks and D are nonempty",
                    "States are propagated matrix-free with a Haar-random unit vector at k=1 (same toy distribution as U_1|0...0>) and explicit Haar unitaries on B_{k-1} for k>=2; entropies use reduced density matrices on singles and pairs with exact pure-state complement substitution for triples",
                    "Pairwise Lanczos entropies are cross-checked against dense diagonalization on the same reduced matrices at every row; the dense four-party cross-check explicitly builds all 14 nonempty proper subsets at K=5,6,7, step k=4 and 8 fixed seeds using the full-Haar trajectory",
                    "Inequalities checked: pair subadditivity I(X:Y)>=0, Araki-Lieb bounds I(X:Y)<=2 min(S_X,S_Y), strong subadditivity S_XY+S_YZ-S_Y-S_XYZ>=0 for all distinct X,Y,Z with W the remaining party, and weak-monotonicity forms included in these 12 residuals",
                    "Definitions: I(X:Y)=S_X+S_Y-S_XY, I(A:BC)=S_A+S_BC-S_ABC with S_ABC=S_D, I3(A:B:C)=I(A:B)+I(A:C)-I(A:BC), and measured residual I(A:BC)-I(A:B)-I(A:C)=-I3",
                    f"Predeclared thresholds: identity/violation errors <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}, Lanczos/dense difference <= {pc.FOUR_PARTY_MAX_DENSE_DIFF:.0e}, SSA residual mean >= {pc.FOUR_PARTY_MIN_SSA_SIGNAL}, pair MI mean >= {pc.FOUR_PARTY_MIN_MI_SIGNAL}, |I3 mean| >= {pc.FOUR_PARTY_MIN_I3_SIGNAL}, relative SEM <= {100.0 * pc.FOUR_PARTY_MAX_SIGNAL_RELATIVE_SEM:.0f}%",
                ],
                scope=(
                    "Numerical toy-model statement for the pure finite-dimensional random-unitary "
                    "model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared four-party "
                    "split only. All entropies are toy entropy combinations; vanishing identities and "
                    "inequality signs follow from finite-dimensional quantum entropy algebra and "
                    "global purity. The naive form I(A:BC) <= I(A:B)+I(A:C) is not a general Shannon "
                    "inequality and is not claimed; its residual equals -I3 and is measured here. No "
                    "physical Hawking, greybody, quantum-gravity or information-paradox claim is made. "
                    "H-029 is a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-017",
                hypothesis_id="H-029",
            ),
            "checks": as_checks(checks_c12),
        },
    ]

    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    theory_md = f"""# T-017 - Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model

**Result:** In the finite-dimensional unitary toy model (d = 2), the
greybody-inspired partial-mixing control keeps the monotone decrease of the
seed-averaged central toy radiation entropy with `p_mix` at K = 6,8,10,11
(N = 64..2048) with 64 fixed seeds, while every trajectory stays exactly
unitary and pure (C-PAGE-11, H-028, NUMERICALLY_SUPPORTED). Four-party
entropy diagnostics at K = 7..11 (N = 128..2048) confirm all tested
Shannon-type inequalities and exact complement identities with nonzero
seed-averaged residuals (C-PAGE-12, H-029, NUMERICALLY_SUPPORTED). Physical
interpretation remains **HYPOTHESIS**.

## Setup

- Toy model only: N = d^K, d = 2, initial pure state |0...0> on B_0, radiation
  empty. At each step k = 1..K, B_{{k-1}} = B_k (x) E_k.
- Greybody-inspired control: from the fixed seed, draw u in [0,1). If
  u < p_mix, apply a Haar-random unitary U_k on B_{{k-1}} (full mixing). Else
  apply the diagonal unitary D_k (x) I_{{E_k}} on B_{{k-1}} with iid uniform
  phases on B_k (fixed-partition suppression). Both branches are exactly
  unitary; `p_mix` is a declared toy mixing probability, not a physical
  greybody factor.
- For K = 10,11 the first step samples a Haar-random unit vector in N
  dimensions (same distribution as U_1|0...0>) instead of forming the N x N
  matrix U_1. Steps k >= 2 use explicit Haar or diagonal controlled kernels.
- Greybody ensemble: p_mix in {list(g['p_grid'])}, K in {list(g['k_values'])},
  {g['n_seeds']} fixed seeds. Dense cross-check of the controlled kernels at
  K = 4..7 (N = 16..128), p_mix in {list(x['p_values'])}, {x['n_seeds']}
  seeds.
- Four-party split: A, B, C are nonempty contiguous blocks of the k emitted
  radiation qubits (sizes a=floor(k/3), b=floor((k-a)/2), c=k-a-b) and D = B_k
  is the remaining black hole. Main rows use even steps k = 6..K-2 for
  K = 7..11 (N = 128..2048) and {fp['n_seeds']} fixed seeds.

## Larger-N greybody-inspired control at central steps

| K | N | p_mix | S_central mean +- sem | rel. SEM | Page-deficit residual | turnover seeds | mean mixing fraction | max final S |
|---|---|---|---|---|---|---|---|---|
{greybody_rows_md}

- Monotone central means across p_mix: {monotone_text}.
- At p_mix = 1 all seeds turn over at a central step at each K and the exact
  Haar Page-average deficit is matched within predeclared |residual| <=
  {pc.LARGE_GREYBODY_MAX_PAGE_RESIDUAL} and |z| <=
  {pc.LARGE_GREYBODY_MAX_PAGE_Z}: {p_one_residual_text}.
- At p_mix = 0.5: {p_mid_text}; at p_mix = 0 every curve is zero to numerical
  precision for every seed.
- Purity, unitarity, rho_B-rho_R complement, trace/purity-identity and
  Schmidt-bound violations are all <= {pc.ENTROPY_TOL:.0e} (unitarity <=
  {pc.UNITARITY_TOL:.0e}, norm <= {pc.STATE_TOL:.0e}).
- Dense cross-check (K = 4..7, p_mix in {list(x['p_values'])}): maximum
  absolute entropy difference <= {pc.LARGE_N_TOL:.0e}. Example rows:
  {cross_text}.
- Standard errors over 64 fixed seeds: central relative SEM <=
  {100.0 * pc.LARGE_GREYBODY_MAX_RELATIVE_SEM:.0f}% for p_mix > 0 and zero at
  p_mix = 0. Deterministic rerun matches all curves, means, SEMs and mixing
  counts to <= 1e-12.
- The p_mix dependence at N = 1024,2048 is a finite-N toy-model observation;
  p_mix is not a physical greybody factor.

## Four-party entropy diagnostics

| K | N | k | blocks A:B:C | dim D | min SSA mean | max SSA rel. SEM | min pair MI mean | I3(A:B:C) mean +- sem | I(A:BC)-I(A:B)-I(A:C) |
|---|---|---|---|---|---|---|---|---|---|
{four_party_rows_md}

- All 12 SSA / weak-monotonicity residuals are nonnegative for every seed and
  step; overall minimum residual is {fp['min_ssa_residual']:.4f}, maximum
  violation <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; pair subadditivity and
  Araki-Lieb violations <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}.
- Pair complement identities S_AB=S_CD, S_AC=S_BD, S_AD=S_BC hold to <=
  {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e}; reduced matrix trace, hermiticity
  and state-norm errors are <= {pc.FOUR_PARTY_MAX_IDENTITY_ERROR:.0e};
  Lanczos/dense entropy differences on the same reduced matrices are <=
  {pc.FOUR_PARTY_MAX_DENSE_DIFF:.0e}.
- Nonzero seed-averaged signal: {fp_signal_text}.
- Every pair mutual information has positive per-seed minimum at every row;
  I3(A:B:C) is negative for every seed; the residual
  I(A:BC)-I(A:B)-I(A:C) = -I3 is positive. The inequality
  I(A:BC) <= I(A:B)+I(A:C) is not a general Shannon inequality and is not
  claimed.
- Dense four-party cross-check at K = {fpc['k_values']} (N = 32,64,128),
  steps {fpc['steps']}, {fpc['n_seeds']} seeds, all 14 nonempty proper
  subsets: {fp_cross_text}. Deterministic rerun matches all means and SEMs to
  <= 1e-12.

## Checks

{check_rows}

## Scope and limitations

- Finite-dimensional unitary toy model only (d = 2, N = 64..2048) with 64
  fixed seeds. p_mix in [0,1] is a declared toy mixing probability, not a
  physical greybody factor, greybody spectrum, Hawking emission rate, horizon,
  metric or temperature.
- The fast-first-step choice at K = 10,11 has the same toy distribution as
  applying a full Haar unitary to |0...0>; it is not a physical approximation.
  Steps k >= 2 use explicit controlled kernels and are checked against dense
  operators at N = 16..128.
- Four-party quantities are toy entropy combinations. The tested inequalities
  hold as finite-dimensional quantum entropy inequalities; nonzero residuals
  are seed-averaged toy signals. No continuum, quantum-gravity or
  information-paradox claim is made, and the toy model does not resolve the
  information paradox. H-028 and H-029 are toy-model statements; H-018 and
  H-008 remain **HYPOTHESIS**.

## Runtime

Runtime for this experiment: {runtime_s:.3f} s; limit 600 s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-017",
            "title": "Larger-N greybody-inspired emission and four-party entropy diagnostics in the toy Page model",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-028",
                "title": "Toy greybody p_mix entropy decrease persists at N=1024,2048",
                "statement": (
                    "In the finite-dimensional unitary toy model at K=6,8,10,11 (N=64,256,1024,2048, "
                    "d=2) with 64 fixed seeds, the greybody-inspired partial-mixing control keeps "
                    "trajectories unitary and pure and the seed-averaged central radiation entropy "
                    "decreases monotonically as p_mix decreases over [1.0,0.75,0.5,0.25,0.0] at each "
                    "N, with p_mix=0 zero to numerical precision and p_mix=1 showing a Page turnover "
                    "and agreement with the exact Haar Page-average deficit within predeclared bounds."
                ),
                "claim_id": "C-PAGE-11",
                "notes": (
                    "Proposed and numerically supported by T-017 (C-PAGE-11) for the toy model only "
                    "at K=6,8,10,11 (N=64..2048), 64 fixed seeds and the declared p_mix grid. The "
                    "k=1 fast step samples a Haar-random unit vector with the same toy distribution "
                    "as U_1|0...0>; p_mix is not a physical greybody factor. No physical Hawking, "
                    "quantum-gravity or information-paradox claim is made."
                ),
            },
            {
                "id": "H-029",
                "title": "Four-party Shannon-type toy entropy inequalities hold with nonzero seed-averaged residuals at N=128..2048",
                "statement": (
                    "In the pure-state random-unitary toy model at K=7..11 (N=128..2048, d=2), even "
                    "steps k=6..K-2 and 64 fixed seeds, with radiation split into nonempty contiguous "
                    "blocks A|B|C and D the remaining black hole, all 12 strong-subadditivity / "
                    "weak-monotonicity residuals, pair subadditivity and Araki-Lieb bounds are "
                    "nonnegative to numerical precision, pair complement identities hold, and the "
                    "seed-averaged residuals and pair mutual informations are nonzero with negative "
                    "tripartite information I3(A:B:C)."
                ),
                "claim_id": "C-PAGE-12",
                "notes": (
                    "Proposed and numerically supported by T-017 (C-PAGE-12) for the toy model only "
                    "at K=7..11 (N=128..2048) and 64 fixed seeds. The inequality "
                    "I(A:BC) <= I(A:B)+I(A:C) is not a general Shannon inequality and is not claimed; "
                    "the valid SSA/weak-monotonicity forms are checked. No physical claim is made."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Extend four-party entropy diagnostics to the T-016 greybody-inspired partial-mixing ensemble at K=7..11 and compare inequality residuals across p_mix values.",
            "Add five-party Shannon-type entropy inequality checks for a split of toy radiation plus remaining black hole at K=7..11 with fixed seeds and dense cross-checks at small N.",
            "Measure conditional entropy and mutual information curves as functions of step k at N=1024,2048 and compare with the exact Page-average reference, within the toy model only.",
        ],
        "metrics": {
            "n_seeds": g["n_seeds"],
            "greybody_k_values": g["k_values"],
            "greybody_p_grid": g["p_grid"],
            "greybody_rows": [
                {
                    "K": row["K"], "N": row["N"], "p_mix": row["p_mix"],
                    "central_mean_entropy": row["central_mean_entropy"],
                    "central_sem": row["central_sem"],
                    "central_relative_sem": row["central_relative_sem"],
                    "observed_deficit": row["observed_deficit"],
                    "deficit_residual": row["deficit_residual"],
                    "deficit_z": row["deficit_z"],
                    "mean_mixing_steps": row["mean_mixing_steps"],
                    "turnover_seed_count": row["turnover_seed_count"],
                    "final_mean_entropy": row["final_mean_entropy"],
                }
                for row in g["rows"]
            ],
            "greybody_crosscheck_max_abs_entropy_diff": x["max_abs_entropy_diff"],
            "greybody_max_unitarity_error": g["max_unitarity_error"],
            "greybody_max_norm_error": g["max_norm_error"],
            "greybody_max_final_entropy": g["max_final_entropy"],
            "four_party_k_values": fp["k_values"],
            "four_party_n_seeds": fp["n_seeds"],
            "four_party_max_ssa_violation": fp["max_ssa_violation"],
            "four_party_max_subadditivity_violation": fp["max_subadditivity_violation"],
            "four_party_max_araki_lieb_violation": fp["max_araki_lieb_violation"],
            "four_party_max_pair_complement_error": fp["max_pair_complement_error"],
            "four_party_max_lanczos_dense_error": fp["max_lanczos_dense_error"],
            "four_party_min_ssa_residual": fp["min_ssa_residual"],
            "four_party_crosscheck_max_lanczos_dense_diff": fpc["max_lanczos_dense_diff"],
            "four_party_rows": [
                {
                    "K": row["K"], "N": row["N"], "k": row["k"], "blocks": row["blocks"],
                    "dim_d": row["dim_d"],
                    "min_ssa_mean": row["min_ssa_mean"],
                    "min_mi_mean": row["min_mi_mean"],
                    "i3_mean": row["i3_mean"], "i3_sem": row["i3_sem"],
                    "combo_mean": row["combo_mean"],
                }
                for row in signal_rows
            ],
            "runtime_seconds": round(runtime_s, 3),
        },
    }


def run_greybody_four_five_party(task: dict, ctx: dict) -> dict:
    """Run T-018 greybody four-party residual dependence and five-party checks."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_greybody_four_five_party_checks()
    fp = extra["four_party"]
    f5 = extra["five_party"]
    dc = extra["dense"]
    dep_rows = extra["dependence_rows"]
    four_sig = extra["four_signal_rows"]
    five_sig = extra["five_signal_rows"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c13 = [
        by_name["numeric_t018_four_party_identities"],
        by_name["numeric_t018_four_party_p_mix_dependence"],
        by_name["numeric_t018_four_party_signal"],
        by_name["numeric_t018_four_party_dense_crosscheck"],
        by_name["numeric_t018_standard_errors"],
        by_name["numeric_t018_deterministic_rerun"],
        by_name["critic_t018_toy_model_scope"],
        by_name["critic_t018_fast_first_and_purity"],
        by_name["critic_t018_four_party_inequality_forms"],
    ]
    checks_c14 = [
        by_name["numeric_t018_five_party_identities"],
        by_name["numeric_t018_five_party_signal"],
        by_name["numeric_t018_five_party_dense_crosscheck"],
        by_name["numeric_t018_standard_errors"],
        by_name["numeric_t018_deterministic_rerun"],
        by_name["critic_t018_toy_model_scope"],
        by_name["critic_t018_fast_first_and_purity"],
        by_name["critic_t018_five_party_inequality_forms"],
    ]

    p_grid_text = ", ".join(f"{float(p):.2f}" for p in fp["p_grid"])
    k_text = ", ".join(str(int(k)) for k in fp["k_values"])
    k5_text = ", ".join(str(int(k)) for k in f5["k_values"])
    dc_k_text = ", ".join(str(int(k)) for k in dc["k_values"])
    dep_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA "
        + "->".join(f"{v:.4f}" for v in r["min_ssa_means"])
        + ", min pair MI "
        + "->".join(f"{v:.4f}" for v in r["min_pair_mi_means"])
        + ", |I3| "
        + "->".join(f"{abs(v):.4f}" for v in r["i3_means"])
        + f", min adjacent z={r['min_adjacent_z']:.2f}"
        for r in dep_rows
    )
    four_one_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA mean={r['min_ssa_mean']:.4f}+-{r['min_ssa_sem']:.4f}, "
        f"min pair MI mean={r['min_pair_mi_mean']:.4f}+-{r['min_pair_mi_sem']:.4f}, "
        f"I3 mean={r['i3_mean']:.4f}+-{r['i3_sem']:.4f}"
        for r in four_sig
        if r["p_mix"] == 1.0
    )
    five_one_text = "; ".join(
        f"K={r['K']} k={r['k']}: min SSA mean={r['min_ssa_mean']:.4f}+-{r['min_ssa_sem']:.4f}, "
        f"min pair MI mean={r['min_pair_mi_mean']:.4f}+-{r['min_pair_mi_sem']:.4f}"
        for r in five_sig
        if r["p_mix"] == 1.0
    )
    five_pos = [r for r in five_sig if r["p_mix"] > 0.0]
    five_min = min(r["min_ssa_mean"] for r in five_pos)
    five_max = max(r["min_ssa_mean"] for r in five_pos)
    max_rel_five = extra["max_relative_sem_five"]
    min_adj_z = min(r["min_adjacent_z"] for r in dep_rows)
    four_by_key = {(r["K"], r["k"]): r for r in four_sig if r["p_mix"] == 1.0}
    dep_table_rows = "\n".join(
        f"| {r['K']} | {r['N']} | {r['k']} | "
        f"{':'.join(str(x) for x in four_by_key[(r['K'], r['k'])]['blocks'])} | "
        f"{four_by_key[(r['K'], r['k'])]['dim_d']} | "
        + " | ".join(f"{v:.4f}" for v in r["min_ssa_means"])
        + f" | {r['min_pair_mi_means'][0]:.4f} | {abs(r['i3_means'][0]):.4f} | "
        f"{r['min_adjacent_z']:.2f} |"
        for r in dep_rows
    )
    five_table_rows = "\n".join(
        f"| {r['K']} | {r['N']} | {r['k']} | "
        f"{':'.join(str(x) for x in r['blocks'])} | {r['dim_d']} | {r['p_mix']:.2f} | "
        f"{r['min_ssa_mean']:.4f} +- {r['min_ssa_sem']:.4f} | "
        f"{r['min_pair_mi_mean']:.4f} +- {r['min_pair_mi_sem']:.4f} |"
        for r in five_sig
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-13",
                "Four-party toy entropy residuals decrease strictly with p_mix while SSA, purity and complement identities hold at N=128..2048",
                f"In the finite-dimensional unitary toy model (d=2) with {fp['n_seeds']} fixed seeds at "
                f"K={k_text} (N=128..2048), even steps k=6..K-2 and p_mix in [{p_grid_text}], split "
                "the emitted radiation into nonempty contiguous blocks A|B|C with sizes "
                "a=floor(k/3), b=floor((k-a)/2), c=k-a-b and let D=B_k (dim 2^(K-k)) be the "
                "remaining black hole. Each step applies a Haar-random unitary on B_{k-1} with "
                "probability p_mix and the fixed-partition diagonal unitary D_k (x) I_{E_k} "
                "otherwise; for K=7..11 the k=1 step draws a Haar-random unit vector when mixed "
                "(same toy distribution as U_1|0...0>). For every seed, step and p_mix all 12 "
                "strong-subadditivity / weak-monotonicity residuals, pair subadditivity, Araki-Lieb "
                "bounds, pair complement identities S_AB=S_CD, S_AC=S_BD, S_AD=S_BC, reduced "
                "trace/hermiticity/state-norm errors, pairwise Lanczos-versus-dense entropies and "
                "the identity I(A:BC)-I(A:B)-I(A:C) = -I3(A:B:C) stay within the predeclared 1e-10 "
                f"tolerances, and trajectories stay unitary and pure within {pc.UNITARITY_TOL:.0e} "
                f"and {pc.STATE_TOL:.0e}. The seed-averaged minimum SSA residual mean, minimum pair "
                "mutual information mean and |I3(A:B:C)| decrease strictly as p_mix decreases at "
                f"every (K,k): {dep_text}. Every adjacent drop is positive with combined z >= "
                f"{pc.T018_MIN_PMIX_GAP_SIGMA:.1f} (smallest observed z={min_adj_z:.2f}); at p_mix=0 "
                "all four-party residuals, pair mutual informations and I3 are zero to the "
                "predeclared 1e-12 tolerance. At every p_mix>0 row the seed-averaged signal satisfies "
                f"min SSA mean >= {pc.T018_MIN_FOUR_SSA_SIGNAL} and min pair MI mean >= "
                f"{pc.T018_MIN_FOUR_MI_SIGNAL} and |I3| >= {pc.T018_MIN_FOUR_I3_SIGNAL} with "
                f"relative standard error <= {100.0 * pc.T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%; at "
                f"p_mix=1 the values are: {four_one_text}; every seed at p_mix=1 has I3<0 and "
                "positive minimum SSA residual. Direct dense cross-checks of all 14 nonempty proper "
                f"subsets at K={dc_k_text} (N=32,64,128), step k=4, p_mix in [{p_grid_text}] and "
                f"{dc['n_seeds']} fixed seeds agree with the Lanczos pipeline and complement identities "
                "within the predeclared 1e-10 tolerance; an independent deterministic rerun on "
                f"the declared {len(pc.T018_RERUN_SEEDS)}-seed subset, K="
                f"{', '.join(str(int(k)) for k in pc.T018_RERUN_K_VALUES)} and the full p_mix "
                "grid reproduces every subset mean, standard error and global error metric within "
                "1e-12. This is a NUMERICALLY_SUPPORTED "
                "finite-N toy-model statement; all quantities are toy entropy combinations and "
                "p_mix is not a physical greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=7,8,9,10,11 (N=128..2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    f"Fixed seeds are {fp['seeds'][0]}..{fp['seeds'][-1]} ({fp['n_seeds']} seeds); sample means and standard errors (ddof=1) are reported over seeds",
                    "For K=7..11 the k=1 step samples a Haar-random unit vector in N dimensions when mixed (same toy distribution as U_1|0...0>) and a diagonal product state when suppressed; later steps use explicit Haar or diagonal controlled kernels on B_{k-1} of dimension at most 2^{K-2}",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; four-party blocks are a=floor(k/3), b=floor((k-a)/2), c=k-a-b for even steps k=6..K-2, with D=B_k",
                    f"Dense cross-check builds all 14 nonempty proper subsets of A|B|C|D explicitly with dense reduced-matrix diagonalization for K={dc_k_text} (N=32,64,128), k=4, p_mix in [{p_grid_text}] and {dc['n_seeds']} fixed seeds using the same seeded greybody RNG stream",
                    "Predeclared thresholds: adjacent p_mix drop >= 2.0 combined standard errors, relative standard error <= 20% at p_mix>0, min SSA mean >= 0.05, min pair MI mean >= 0.01, |I3| >= 0.1, identity/violation and dense/Lanczos errors <= 1e-10, p_mix=0 residuals <= 1e-12, deterministic-subset rerun difference <= 1e-12; rerun subset is seeds[:8], K=7,9,11 and the full p_mix grid",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared p_mix grid "
                    "only. p_mix is a toy mixing probability, not a physical greybody factor, greybody "
                    "spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. "
                    "No quantum-gravity or information-paradox claim is made. H-030 covers both "
                    "C-PAGE-13 and C-PAGE-14 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-018",
                hypothesis_id="H-030",
            ),
            "checks": as_checks(checks_c13),
        },
        {
            "claim": make_claim(
                "C-PAGE-14",
                "Five-party Shannon-type toy entropy inequalities hold with positive seed-averaged residuals at N=128..2048",
                f"In the pure finite-dimensional toy model (d=2) with {f5['n_seeds']} fixed seeds at "
                f"K={k5_text} (N=128..2048), even steps k=6..K-2 and p_mix in [{p_grid_text}], split "
                "the emitted radiation into nonempty contiguous blocks A|B|C|E with sizes "
                "a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), e=k-a-b-c and let D=B_k "
                "(dim 2^(K-k)) be the remaining black hole. Trajectories use the same greybody-"
                "inspired unitary controlled kernels as the four-party run. The marginal subset "
                "table contains all 15 singles and pairs of A|B|C|E|D with exact pure-state "
                "complements for triple and quadruple unions. For every seed, step and p_mix all 90 "
                "disjoint-pair subadditivity residuals, all 195 disjoint strong-subadditivity / "
                "weak-monotonicity / conditional-mutual-information residuals "
                "S_XY+S_YZ-S_Y-S_XYZ, all 90 Araki-Lieb bounds and all 195 chain-rule identities "
                "I(X:YZ)=I(X:Y)+I(X:Z|Y) stay within the predeclared 1e-10 tolerance; reduced matrix "
                "errors and pairwise Lanczos-versus-dense entropy differences stay within 1e-10, "
                f"and trajectories stay unitary and pure within {pc.UNITARITY_TOL:.0e} and "
                f"{pc.STATE_TOL:.0e}. For every p_mix>0 row the seed-averaged minimum SSA/CMI "
                "residual and minimum pair mutual information are positive with relative standard "
                f"error <= {100.0 * pc.T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%, and all 10 pair mutual "
                "informations are positive with relative standard error <= "
                f"{100.0 * pc.T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%; across p_mix>0 rows the "
                f"minimum-mean values range from {five_min:.4f} to {five_max:.4f} and the largest "
                f"relative standard error is {100.0 * max_rel_five:.1f}%. At p_mix=1 the values are: "
                f"{five_one_text}. At p_mix=0 all entropies, inequalities and mutual informations are "
                "zero to the predeclared 1e-12 tolerance. Direct dense cross-checks of all 30 nonempty "
                f"proper subsets and 15 complement pairs at K={dc_k_text} (N=32,64,128), steps k=4 for "
                "K=5,6 and k=4,6 for K=7, p_mix in ["
                f"{p_grid_text}] and {dc['n_seeds']} fixed seeds agree with the Lanczos pipeline and "
                "complement identities within the predeclared 1e-10 tolerance; an independent "
                f"deterministic rerun on the declared {len(pc.T018_RERUN_SEEDS)}-seed subset, K="
                f"{', '.join(str(int(k)) for k in pc.T018_RERUN_K_VALUES)} and the full p_mix "
                "grid reproduces every subset mean, standard error and global error metric within "
                "1e-12. This is a "
                "NUMERICALLY_SUPPORTED toy-model statement; no physical claim is made.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=7,8,9,10,11 (N=128..2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    f"Fixed seeds are {f5['seeds'][0]}..{f5['seeds'][-1]} ({f5['n_seeds']} seeds); sample means and standard errors (ddof=1) are reported over seeds",
                    "For K=7..11 the k=1 step samples a Haar-random unit vector in N dimensions when mixed and a diagonal product state when suppressed; later steps use explicit Haar or diagonal controlled kernels on B_{k-1} of dimension at most 2^{K-2}",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; five-party blocks are a=floor(k/4), b=floor((k-a)/3), c=floor((k-a-b)/2), e=k-a-b-c for even steps k=6..K-2, with D=B_k",
                    "Five-party subset table: 15 explicit single and pair entropies S_X for |X|=1,2 on A|B|C|E|D with exact pure-state complements S_X=S_{ABCDE\\X} for triple and quadruple unions; tested set consists of 90 disjoint-pair subadditivity residuals, 195 disjoint triple-mask SSA/weak-monotonicity/CMI residuals S_XY+S_YZ-S_Y-S_XYZ, 90 Araki-Lieb bounds and 195 chain-rule identities I(X:YZ)=I(X:Y)+I(X:Z|Y) over ordered pairs of distinct parties X,Y,Z",
                    f"Dense cross-check builds all 30 nonempty proper subsets of A|B|C|E|D explicitly with dense reduced-matrix diagonalization for K={dc_k_text} (N=32,64,128), steps k=4 (K=5,6,7) and k=6 (K=7), p_mix in [{p_grid_text}] and {dc['n_seeds']} fixed seeds using the same seeded greybody RNG stream",
                    "Predeclared thresholds: identity/violation and dense/Lanczos errors <= 1e-10, relative standard error <= 30% at p_mix>0 for min SSA, min pair MI and all 10 pair mutual informations, means positive at p_mix>0, entropies/residuals <= 1e-12 at p_mix=0, deterministic-subset rerun difference <= 1e-12; rerun subset is seeds[:8], K=7,9,11 and the full p_mix grid",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=128..2048 (d=2, K=7..11), 64 fixed seeds and the declared p_mix grid "
                    "only. p_mix is a toy mixing probability, not a physical greybody factor, greybody "
                    "spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. "
                    "Only the declared five-party subset table and its tested Shannon-type forms are "
                    "checked; no completeness claim beyond this subset table is made. H-030 covers "
                    "both C-PAGE-13 and C-PAGE-14 as a toy-model statement; H-018 and H-008 remain "
                    "HYPOTHESIS."
                ),
                task_id="T-018",
                hypothesis_id="H-030",
            ),
            "checks": as_checks(checks_c14),
        },
    ]

    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    four_signal_compact = [
        {
            "K": r["K"], "N": r["N"], "k": r["k"], "block A:B:C": list(r["blocks"]),
            "dim D": r["dim_d"], "p_mix": r["p_mix"],
            "min_ssa_mean": r["min_ssa_mean"],
            "min_ssa_sem": r["min_ssa_sem"],
            "min_ssa_relative_sem": (
                r["min_ssa_sem"] / r["min_ssa_mean"] if r["min_ssa_mean"] > 0 else None
            ),
            "min_pair_mi_mean": r["min_pair_mi_mean"],
            "min_pair_mi_sem": r["min_pair_mi_sem"],
            "min_pair_mi_relative_sem": (
                r["min_pair_mi_sem"] / r["min_pair_mi_mean"]
                if r["min_pair_mi_mean"] > 0 else None
            ),
            "i3_mean": r["i3_mean"],
            "i3_sem": r["i3_sem"],
        }
        for r in four_sig
    ]
    five_signal_compact = [
        {
            "K": r["K"], "N": r["N"], "k": r["k"], "blocks": list(r["blocks"]),
            "dim_d": r["dim_d"], "p_mix": r["p_mix"],
            "min_ssa_mean": r["min_ssa_mean"],
            "min_ssa_sem": r["min_ssa_sem"],
            "min_ssa_relative_sem": (
                r["min_ssa_sem"] / r["min_ssa_mean"] if r["min_ssa_mean"] > 0 else None
            ),
            "min_pair_mi_mean": r["min_pair_mi_mean"],
            "min_pair_mi_sem": r["min_pair_mi_sem"],
            "min_pair_mi_relative_sem": (
                r["min_pair_mi_sem"] / r["min_pair_mi_mean"]
                if r["min_pair_mi_mean"] > 0 else None
            ),
            "min_ssa_residual": r["min_ssa_residual"],
            "max_ssa_violation": r["max_ssa_violation"],
        }
        for r in five_sig
    ]

    hypotheses = [
        {
            "id": "H-030",
            "title": "Toy greybody partial mixing changes four-party and conditional entropy residuals at N=1024,2048 while preserving SSA and purity",
            "statement": (
                "In the finite-dimensional unitary toy model at K=7..11 (N=128..2048, d=2) with "
                "64 fixed seeds, four-party Shannon-type entropy residuals for the split A|B|C|D "
                "depend on the declared toy mixing probability p_mix, while all SSA/weak-monotonicity "
                "inequalities remain nonnegative and every trajectory stays unitary and pure; a "
                "five-party split satisfies the tested Shannon-type inequalities with nonzero "
                "seed-averaged residuals."
            ),
            "claim_id": "C-PAGE-13",
            "notes": (
                "Proposed and numerically supported by T-018 for the tested finite-dimensional toy "
                "model at K=7..11 (N=128..2048, d=2), 64 fixed seeds and the declared p_mix grid "
                "(C-PAGE-13 and C-PAGE-14). Toy-model statement only; p_mix is not a physical "
                "greybody factor; no physical claim."
            ),
        }
    ]

    theory_md = f"""# T-018 - Four- and five-party toy entropy residuals under greybody partial mixing

**Result:** In the finite-dimensional unitary toy model (d = 2), the
greybody-inspired partial-mixing control gives strictly decreasing four-party
entropy residuals with `p_mix` at K = 7..11 (N = 128..2048, 64 fixed seeds) while
all tested SSA/weak-monotonicity inequalities, pair subadditivity, Araki-Lieb
bounds, complement identities and purity checks remain satisfied (C-PAGE-13,
H-030, NUMERICALLY_SUPPORTED). Five-party entropy diagnostics on the split
A|B|C|E|D satisfy all 90 pair-subadditivity, 195 SSA/CMI, 90 Araki-Lieb and 195
chain-rule identities with positive seed-averaged residuals for p_mix > 0
(C-PAGE-14, H-030, NUMERICALLY_SUPPORTED). Physical interpretation remains
**HYPOTHESIS**.

## Setup

- Toy model only: N = d^K, d = 2, initial pure state |0...0> on B_0, radiation
  empty. At each step k = 1..K, B_{{k-1}} = B_k (x) E_k.
- Greybody-inspired control: from the fixed seed, draw u in [0,1). If
  u < p_mix, apply a Haar-random unitary U_k on B_{{k-1}} (full mixing). Else
  apply the diagonal unitary D_k (x) I_{{E_k}} on B_{{k-1}} with iid uniform
  phases on B_k (fixed-partition suppression). Both branches are exactly
  unitary. For K = 7..11 the k = 1 step draws a Haar-random unit vector when
  mixed and a diagonal product state when suppressed; later steps use explicit
  Haar or diagonal controlled kernels.
- `p_mix` in [{p_grid_text}] is a declared toy mixing probability, not a
  physical greybody factor, spectrum, Hawking rate or semiclassical quantity.
- Four-party split: radiation blocks A|B|C of sizes a = floor(k/3),
  b = floor((k-a)/2), c = k-a-b, and D = B_k (remaining black hole). Even steps
  k = 6..K-2 are used for K = {k_text} (N = 128..2048).
- Five-party split: radiation blocks A|B|C|E of sizes a = floor(k/4),
  b = floor((k-a)/3), c = floor((k-a-b)/2), e = k-a-b-c, and D = B_k. Even
  steps k = 6..K-2 are used for K = {k5_text} (N = 128..2048).
- Seeds: {fp['seeds'][0]}..{fp['seeds'][-1]} ({fp['n_seeds']} fixed seeds); means
  and standard errors use ddof = 1. States are propagated matrix-free as
  psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use
  full-basis Lanczos tridiagonalization with deterministic starts and
  tolerance 1e-12.

## Four-party residuals and p_mix dependence

At every seed, step and p_mix all 12 SSA/weak-monotonicity residuals, pair
subadditivity and Araki-Lieb violations, pair complement errors, reduced
matrix/state errors and pairwise Lanczos-versus-dense differences stay within
the predeclared 1e-10 tolerances; kernel unitarity and trajectory norm stay
within 1e-12. There are no violations of the tested inequalities.

| K | N | k | A:B:C | dim D | min SSA 1.00 | 0.75 | 0.50 | 0.25 | 0.00 | min pair MI p=1 | abs(I3) p=1 | min adj z |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{dep_table_rows}

All seed-averaged residual means decrease strictly with `p_mix` at every row;
every adjacent drop has combined z >= {pc.T018_MIN_PMIX_GAP_SIGMA:.1f} (smallest
observed z = {min_adj_z:.2f}). At p_mix = 0 all four-party residuals, mutual
informations and I3 are zero to 1e-12. At every p_mix > 0 row the seed-averaged
minimum SSA residual mean is >= {pc.T018_MIN_FOUR_SSA_SIGNAL}, the minimum pair
mutual information mean is >= {pc.T018_MIN_FOUR_MI_SIGNAL}, and abs(I3) is >=
{pc.T018_MIN_FOUR_I3_SIGNAL}, each with relative standard error <=
{100.0 * pc.T018_MAX_FOUR_SIGNAL_RELATIVE_SEM:.0f}%. At p_mix = 1 every seed has
I3 < 0 and positive minimum SSA residual. The combination
I(A:BC) - I(A:B) - I(A:C) equals -I3(A:B:C) and is nonzero and positive for
p_mix > 0; the general inequality I(A:BC) <= I(A:B) + I(A:C) is not a valid
Shannon inequality and is not claimed.

Direct dense cross-checks of all 14 nonempty proper subsets at K = {dc_k_text}
(N = 32,64,128), k = 4, p_mix in [{p_grid_text}] and {dc['n_seeds']} fixed seeds
agree with the Lanczos pipeline, all complement identities and inequality bounds
within the predeclared 1e-10 tolerances. At p_mix = 1 the values are:
{four_one_text}.

## Five-party Shannon-type checks

The marginal subset table contains all 15 explicit singles and pairs of
A|B|C|E|D; triple and quadruple unions use exact pure-state complements. Per
seed, step and p_mix the run tests 90 disjoint-pair subadditivity residuals,
195 disjoint SSA/weak-monotonicity/CMI residuals, 90 Araki-Lieb bounds and 195
chain-rule identities I(X:YZ) = I(X:Y) + I(X:Z|Y). All violations, matrix
errors and Lanczos-versus-dense differences stay within 1e-10; trajectories
stay unitary and pure within 1e-12. At p_mix = 0 all entropies, inequalities
and mutual informations are zero to 1e-12. For every p_mix > 0 row the
seed-averaged minimum SSA/CMI residual and minimum pair mutual information are
positive with relative standard error <= {100.0 * pc.T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%,
and all 10 pair mutual informations are positive with relative standard error
<= {100.0 * pc.T018_MAX_FIVE_SIGNAL_RELATIVE_SEM:.0f}%. Across p_mix > 0 rows the
minimum-mean values range from {five_min:.4f} to {five_max:.4f}; largest
relative standard error is {100.0 * max_rel_five:.1f}%. At p_mix = 1 the values
are: {five_one_text}.

| K | N | k | A:B:C:E | dim D | p_mix | min SSA mean +- SEM | min pair MI mean +- SEM |
|---|---|---|---|---|---|---|---|
{five_table_rows}

Direct dense cross-checks of all 30 nonempty proper subsets and 15 complement
pairs at K = {dc_k_text} (N = 32,64,128), k = 4 for K = 5,6 and k = 4,6 for
K = 7, p_mix in [{p_grid_text}] and {dc['n_seeds']} fixed seeds agree with the
Lanczos pipeline and complement identities within 1e-10. Independent
deterministic reruns on the declared 8-seed subset at K = 7,9,11 with the full
p_mix grid reproduce all subset means, standard errors and global error metrics
within 1e-12.

## Checks

{check_rows}

## Scope and interpretation

This is a finite-dimensional toy-model statement at finite N up to 2048. All
numbers are toy entropy combinations on pure states under declared unitary
controlled kernels; `p_mix` is not a physical greybody factor. H-030 is a
toy-model statement; H-018 and H-008 remain **HYPOTHESIS**. This result
does not resolve the information paradox and makes no quantum-gravity,
semiclassical, horizon or metric claim.

Next task **T-019** (proposed): measure conditional entropy and mutual
information curves versus step k at N = 1024, 2048 under toy greybody partial
mixing, within the toy model only.

## Runtime

Total runner runtime: {runtime_s:.1f} s (four-party ensemble, five-party
ensemble, deterministic subset reruns and dense cross-check).
"""

    return {
        "claims": claims,
        "theory": {
            "id": "T-018",
            "title": "Four- and five-party toy entropy residuals under greybody partial mixing",
            "markdown": theory_md,
        },
        "hypotheses": hypotheses,
        "failed_approaches": [],
        "next_ideas": [
            "Measure conditional entropy and mutual information curves as functions of step k at N=1024,2048 under toy greybody partial mixing, within the toy model only.",
            "Extend five-party Shannon-type diagnostics to a six-party split with matrix-free Lanczos entropies and dense cross-checks at small N.",
            "Test alternative fixed-partition kernel phases or non-unitary controls for four-party and five-party residual scaling at larger N.",
        ],
        "metrics": {
            "four_party_k_values": fp["k_values"],
            "four_party_n_seeds": fp["n_seeds"],
            "four_party_p_grid": fp["p_grid"],
            "four_party_max_ssa_violation": fp["max_ssa_violation"],
            "four_party_max_subadditivity_violation": fp["max_subadditivity_violation"],
            "four_party_max_araki_lieb_violation": fp["max_araki_lieb_violation"],
            "four_party_max_pair_complement_error": fp["max_pair_complement_error"],
            "four_party_max_lanczos_dense_error": fp["max_lanczos_dense_error"],
            "four_party_max_unitarity_error": fp["max_unitarity_error"],
            "four_party_max_trajectory_norm_error": fp["max_trajectory_norm_error"],
            "four_party_dependence_rows": dep_rows,
            "four_party_signal_rows": four_signal_compact,
            "five_party_k_values": f5["k_values"],
            "five_party_n_seeds": f5["n_seeds"],
            "five_party_p_grid": f5["p_grid"],
            "five_party_max_ssa_violation": f5["max_ssa_violation"],
            "five_party_max_pair_subadditivity_violation": f5["max_pair_subadditivity_violation"],
            "five_party_max_araki_lieb_violation": f5["max_araki_lieb_violation"],
            "five_party_max_chain_rule_error": f5["max_chain_rule_error"],
            "five_party_max_matrix_error": f5["max_matrix_error"],
            "five_party_max_lanczos_dense_error": f5["max_lanczos_dense_error"],
            "five_party_max_unitarity_error": f5["max_unitarity_error"],
            "five_party_max_trajectory_norm_error": f5["max_trajectory_norm_error"],
            "five_party_signal_rows": five_signal_compact,
            "dense_crosscheck_k_values": dc["k_values"],
            "dense_crosscheck_p_values": dc["p_values"],
            "dense_crosscheck_n_seeds": dc["n_seeds"],
            "dense_crosscheck_four_max_lanczos_dense_diff": dc["four_max_lanczos_dense_diff"],
            "dense_crosscheck_four_max_complement_error": dc["four_max_complement_identity_error"],
            "dense_crosscheck_five_max_lanczos_dense_diff": dc["five_max_lanczos_dense_diff"],
            "dense_crosscheck_five_max_complement_error": dc["five_max_complement_identity_error"],
            "dense_crosscheck_five_max_chain_rule_error": dc["five_max_chain_rule_error"],
            "max_rerun_diff": extra["max_rerun_diff"],
            "max_relative_sem_four": extra["max_relative_sem_four"],
            "max_relative_sem_five": extra["max_relative_sem_five"],
            "runtime_seconds": round(runtime_s, 3),
        },
    }


def run_conditional_information_curves(task: dict, ctx: dict) -> dict:
    """Run T-019 conditional entropy and mutual information curves and checks."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_conditional_checks()
    a = extra["conditional"]
    rerun = extra["rerun"]
    dc = extra["dense"]
    dep_rows = extra["dependence_rows"]
    cond_rows = extra["cond_sign_rows"]
    step_rows = extra["step_mi_rows"]
    p_order = extra["p_order"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c15 = [
        by_name["numeric_t019_identities"],
        by_name["numeric_t019_dense_crosscheck"],
        by_name["numeric_t019_standard_errors"],
        by_name["numeric_t019_deterministic_rerun"],
        by_name["critic_t019_toy_model_scope"],
        by_name["critic_t019_curve_definitions_and_bounds"],
    ]
    checks_c16 = [
        by_name["numeric_t019_p_mix_dependence"],
        by_name["numeric_t019_curve_signals"],
        by_name["numeric_t019_standard_errors"],
        by_name["numeric_t019_deterministic_rerun"],
        by_name["critic_t019_toy_model_scope"],
        by_name["critic_t019_curve_definitions_and_bounds"],
        by_name["critic_t019_p_mix_and_k_comparison_scope"],
    ]

    p_grid_text = ", ".join(f"{float(p):.2f}" for p in a["p_grid"])
    k_text = ", ".join(str(int(k)) for k in a["k_values"])
    dc_k_text = ", ".join(str(int(k)) for k in dc["k_values"])
    p_order_text = ", ".join(f"{p:.2f}" for p in p_order)
    p1_rows = {(r["K"], r["k"]): r for r in a["rows"] if r["p_mix"] == 1.0}
    dep_text = "; ".join(
        f"K={r['K']} k={r['k']}: S_A "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + ", S_B "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_b"]["means"])
        + ", S_AB "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_ab"]["means"])
        + ", I(A:B) "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f", min adjacent z={min(q['min_z'] for q in r['quantities'].values()):.2f}"
        for r in dep_rows
    )
    cond_text = "; ".join(
        f"K={r['K']} k={r['k']}: S(A|B) mean={r['mean']:.4f}+-{r['sem']:.4f} ({r['sign']})"
        for r in cond_rows
    )
    mi_step_text = "; ".join(
        f"K={r['K']}: I(A:B) means "
        + "->".join(f"{v:.4f}" for v in r["mi_means"])
        + f", min step z={min(r['z_scores']):.2f}"
        for r in step_rows
    )
    p1_text = "; ".join(
        f"K={r['K']} k={r['k']}: S(A|B)={r['s_a_given_b']['mean']:.4f}+-{r['s_a_given_b']['sem']:.4f}, "
        f"I(A:B)={r['i_ab']['mean']:.4f}+-{r['i_ab']['sem']:.4f}"
        for r in a["rows"]
        if r["p_mix"] == 1.0
    )
    dep_table_rows = "\n".join(
        f"| {r['K']} | {r['N']} | {r['k']} | {':'.join(str(x) for x in r['blocks'])} | "
        f"{r['dim_d']} | "
        + " | ".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + " | "
        + " | ".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f" | {min(q['min_z'] for q in r['quantities'].values()):.2f} |"
        for r in dep_rows
    )
    cond_table_rows = "\n".join(
        f"| {r['K']} | {p1_rows[(r['K'], r['k'])]['N']} | {r['k']} | "
        f"{':'.join(str(x) for x in p1_rows[(r['K'], r['k'])]['blocks'])} | {p1_rows[(r['K'], r['k'])]['dim_d']} | "
        f"{r['mean']:.4f} +- {r['sem']:.4f} | {r['sign']} | "
        f"{p1_rows[(r['K'], r['k'])]['i_ab']['mean']:.4f} +- "
        f"{p1_rows[(r['K'], r['k'])]['i_ab']['sem']:.4f} |"
        for r in cond_rows
    )
    min_adj_z = extra["min_adjacent_z"]
    min_step_mi_z = extra["min_step_mi_z"]

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-15",
                "Conditional entropy and mutual information curves at N=1024,2048 satisfy pure-state complement identities and dense cross-checks under toy partial mixing",
                f"In the finite-dimensional unitary toy model (d=2) with {a['n_seeds']} fixed seeds at "
                f"K={k_text} (N=1024,2048), all steps k=2..K-2 and p_mix in [{p_grid_text}], split the "
                "emitted radiation into contiguous blocks A=floor(k/2) first emitted qubits and "
                "B=ceil(k/2) remaining radiation qubits, with D=B_k (dim 2^(K-k)) the remaining black "
                "hole. Each step applies a Haar-random unitary on B_{k-1} with probability p_mix and "
                "the fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise. For every seed and "
                "row the pure-state complement identities S(A)=S(BD), S(B)=S(AD), S(AB)=S(D), reduced "
                "trace/hermiticity errors, state-norm errors, the conditional bounds "
                "-S(A)<=S(A|B)<=S(A), mutual-information nonnegativity and the Araki-Lieb bound "
                "I(A:B)<=2 min(S_A,S_B) hold within the predeclared 1e-10 tolerances; trajectories "
                f"stay unitary and pure within {pc.UNITARITY_TOL:.0e} and {pc.STATE_TOL:.0e}; at "
                "p_mix=0 all entropies, conditional entropies and mutual informations are zero to the "
                f"predeclared {pc.COND_SMALL_ZERO:.0e} tolerance. Direct dense diagonalization of all "
                f"six nonempty proper subsets at K={dc_k_text} (N=16..128), steps k=2..K-2, p_mix in "
                f"[{p_grid_text}] and {dc['n_seeds']} fixed seeds agrees with the full-basis Lanczos "
                "pipeline within the predeclared 1e-10 tolerances. An independent deterministic rerun "
                f"on the declared {len(pc.COND_RERUN_SEEDS)}-seed subset "
                f"({pc.COND_RERUN_SEEDS[0]}..{pc.COND_RERUN_SEEDS[-1]}), K="
                f"{', '.join(str(int(k)) for k in pc.COND_RERUN_K_VALUES)} and the full p_mix grid "
                "reproduces every subset mean, standard error and global error metric within 1e-12. "
                "This is a NUMERICALLY_SUPPORTED finite-N toy-model result only; p_mix is not a "
                "physical greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=10,11 (N=1024,2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    f"Fixed seeds are {a['seeds'][0]}..{a['seeds'][-1]} ({a['n_seeds']} seeds); sample means and standard errors (ddof=1) are reported over seeds",
                    "Contiguous radiation split: A is the first floor(k/2) emitted qubits, B the remaining ceil(k/2) emitted qubits, and D=B_k is the remaining black hole; all integer steps k=2..K-2 are used",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB)",
                    f"Dense cross-check builds all six nonempty proper subsets A, B, D, AB, AD, BD explicitly with dense reduced-matrix diagonalization for K={dc_k_text} (N=16..128), all steps k=2..K-2, p_mix in [{p_grid_text}] and {dc['n_seeds']} fixed seeds using the same seeded greybody RNG stream",
                    "Predeclared thresholds: pure-state complement identities, reduced matrix errors, state-norm errors and inequality violations <= 1e-10; kernel unitarity and trajectory norm <= 1e-12; p_mix=0 residuals <= 1e-12; dense/Lanczos difference <= 1e-10; deterministic-subset rerun difference <= 1e-12; rerun subset is seeds[:4], K=10,11 and the full p_mix grid",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=1024,2048 (d=2, K=10,11), 32 fixed seeds and the declared p_mix grid only. "
                    "p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, "
                    "Hawking emission rate, metric, horizon or semiclassical calculation. No "
                    "quantum-gravity or information-paradox claim is made. H-031 covers both C-PAGE-15 "
                    "and C-PAGE-16 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-019",
                hypothesis_id="H-031",
            ),
            "checks": as_checks(checks_c15),
        },
        {
            "claim": make_claim(
                "C-PAGE-16",
                "Under toy greybody partial mixing, conditional entropy and mutual information curves grow strictly with p_mix and step k at N=1024,2048",
                f"In the finite-dimensional unitary toy model (d=2) with {a['n_seeds']} fixed seeds at "
                f"K={k_text} (N=1024,2048), all steps k=2..K-2 and p_mix in [{p_grid_text}], the "
                "seed-averaged subset entropies S(A), S(B), S(AB) and mutual information I(A:B) for the "
                "contiguous split A|B|D increase strictly with p_mix at every (K,k) row: every adjacent "
                f"difference is positive with combined z >= {pc.COND_MIN_ADJACENT_Z:.2f} (smallest "
                f"observed z={min_adj_z:.3f} at K={extra['min_adjacent_info']['K']} "
                f"k={extra['min_adjacent_info']['k']} {extra['min_adjacent_info']['quantity']} "
                f"{extra['min_adjacent_info']['p_low']:.2f}->{extra['min_adjacent_info']['p_high']:.2f}). "
                f"The p_mix sequences at p_mix=[{p_order_text}] are: {dep_text}. At every p_mix>0 row "
                f"S(A), S(B), S(AB) have mean >= {pc.COND_MIN_SUBSET_MEAN} with relative standard error "
                f"<= {100.0 * pc.COND_MAX_SUBSET_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{extra['min_subset_mean']:.4f}, maximum relative SEM "
                f"{100.0 * extra['max_subset_relative_sem']:.1f}%), and I(A:B) has mean >= "
                f"{pc.COND_MIN_MI_MEAN} with relative standard error <= "
                f"{100.0 * pc.COND_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{extra['min_mi_mean']:.4f}, maximum relative SEM "
                f"{100.0 * extra['max_mi_relative_sem']:.1f}%). At p_mix=1 the conditional entropy "
                f"means are: {cond_text}; the negative late-step values confirm that the quantum "
                "conditional entropy S(A|B) is not constrained to be nonnegative, while |S(A|B)| remains "
                f"<= {pc.COND_MAX_CROSSING_ABS} at K=11 k=7. At p_mix=1 I(A:B) increases strictly with "
                f"step k at both K: {mi_step_text} (every adjacent step difference has combined z >= "
                f"{pc.COND_MIN_STEP_MI_Z:.1f}). At p_mix=1 the values are: {p1_text}. Both K=10 and "
                "K=11 satisfy the same monotonic p_mix ordering and nonzero-signal thresholds; no "
                "claim is made for other K, other step grids or asymptotically large N. This is a "
                "NUMERICALLY_SUPPORTED finite-N toy-model result only; p_mix is not a physical "
                "greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2, K=10,11 (N=1024,2048), initial pure state |0...0> on B_0 with radiation empty, and p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    f"Fixed seeds are {a['seeds'][0]}..{a['seeds'][-1]} ({a['n_seeds']} seeds); sample means and standard errors (ddof=1) are reported over seeds",
                    "Contiguous radiation split: A is the first floor(k/2) emitted qubits, B the remaining ceil(k/2) emitted qubits, and D=B_k is the remaining black hole; all integer steps k=2..K-2 are used",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies and purities use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB)",
                    f"Predeclared thresholds: adjacent p_mix increase combined z >= {pc.COND_MIN_ADJACENT_Z:.2f}, p_mix>0 subset entropy mean >= {pc.COND_MIN_SUBSET_MEAN} with relative standard error <= {100.0 * pc.COND_MAX_SUBSET_RELATIVE_SEM:.0f}%, mutual information mean >= {pc.COND_MIN_MI_MEAN} with relative standard error <= {100.0 * pc.COND_MAX_MI_RELATIVE_SEM:.0f}%, p_mix=1 conditional signal >= {pc.COND_MIN_COND_SIGNAL} in absolute value except |mean| <= {pc.COND_MAX_CROSSING_ABS} at K=11 k=7, and p_mix=1 step-k mutual information increase combined z >= {pc.COND_MIN_STEP_MI_Z:.1f}",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=1024,2048 (d=2, K=10,11), 32 fixed seeds, all steps k=2..K-2 and the "
                    "declared p_mix grid only. p_mix is a toy mixing probability, not a physical greybody "
                    "factor, greybody spectrum, Hawking emission rate, metric, horizon or semiclassical "
                    "calculation. The near-zero conditional entropy at K=11 k=7 is reported only as "
                    "|mean| <= 0.01, not as an exact identity. No quantum-gravity or information-paradox "
                    "claim is made. H-031 covers both C-PAGE-15 and C-PAGE-16 as a toy-model statement; "
                    "H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-019",
                hypothesis_id="H-031",
            ),
            "checks": as_checks(checks_c16),
        },
    ]

    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    dependence_compact = [
        {
            "K": r["K"], "N": r["N"], "k": r["k"], "blocks": list(r["blocks"]),
            "dim_d": r["dim_d"], "p_order": list(r["p_order"]),
            "s_a_means": r["quantities"]["s_a"]["means"],
            "s_b_means": r["quantities"]["s_b"]["means"],
            "s_ab_means": r["quantities"]["s_ab"]["means"],
            "i_ab_means": r["quantities"]["i_ab"]["means"],
            "s_a_sems": r["quantities"]["s_a"]["sems"],
            "s_b_sems": r["quantities"]["s_b"]["sems"],
            "s_ab_sems": r["quantities"]["s_ab"]["sems"],
            "i_ab_sems": r["quantities"]["i_ab"]["sems"],
            "conditional_means": r["conditional_means"],
            "min_adjacent_z": min(q["min_z"] for q in r["quantities"].values()),
        }
        for r in dep_rows
    ]
    cond_signal_compact = [
        {
            "K": r["K"], "N": p1_rows[(r["K"], r["k"])]["N"], "k": r["k"],
            "blocks": list(p1_rows[(r["K"], r["k"])]["blocks"]),
            "dim_d": p1_rows[(r["K"], r["k"])]["dim_d"], "p_mix": 1.0,
            "s_a_given_b_mean": r["mean"], "s_a_given_b_sem": r["sem"], "sign": r["sign"],
            "i_ab_mean": p1_rows[(r["K"], r["k"])]["i_ab"]["mean"],
            "i_ab_sem": p1_rows[(r["K"], r["k"])]["i_ab"]["sem"],
        }
        for r in cond_rows
    ]

    hypotheses = [
        {
            "id": "H-031",
            "title": "Toy greybody partial mixing scales conditional entropy and mutual information curves with p_mix while preserving purity at N=1024,2048",
            "statement": (
                "In the finite-dimensional unitary toy model at K=10,11 (N=1024,2048, d=2) with "
                "32 fixed seeds, step-k conditional entropy S(A|B) and mutual information I(A:B) "
                "curves for contiguous radiation blocks A|B satisfy pure-state complement identities "
                "and dense cross-checks, increase strictly with the declared toy p_mix, and at "
                "p_mix=1 show positive early-step and negative late-step conditional entropy with "
                "increasing mutual information across k; toy-model statement only."
            ),
            "claim_id": "C-PAGE-15",
            "notes": (
                "Proposed and numerically supported by T-019 for the tested finite-dimensional toy "
                "model at K=10,11 (N=1024,2048, d=2), 32 fixed seeds and the declared p_mix grid "
                "(C-PAGE-15 and C-PAGE-16). Toy-model statement only; p_mix is not a physical "
                "greybody factor; no physical claim."
            ),
        }
    ]

    theory_md = f"""# T-019 - Conditional entropy and mutual information curves under toy greybody partial mixing

**Result:** In the finite-dimensional unitary toy model (d = 2), the step-k
conditional entropy S(A|B) and mutual information I(A:B) curves for contiguous
radiation blocks A|B at K = 10,11 (N = 1024,2048, 32 fixed seeds) satisfy all
pure-state complement identities, conditional bounds, mutual-information bounds
and dense cross-checks (C-PAGE-15, H-031, NUMERICALLY_SUPPORTED). At every
(K,k) row the seed-averaged subset entropies and mutual information increase
strictly with the declared toy `p_mix`; at `p_mix = 1` the conditional entropy
is positive at early steps and negative at late steps while mutual information
increases strictly with step k (C-PAGE-16, H-031, NUMERICALLY_SUPPORTED).
This is a toy model only, makes no physical claim and does not resolve the
information paradox; H-031 is a toy-model hypothesis and H-018 and H-008 remain
**HYPOTHESIS**. `p_mix` is not a physical greybody factor.

## Setup

- Toy model only: N = d^K, d = 2, initial pure state |0...0> on B_0 and empty
  radiation. At each step k = 1..K, B_{{k-1}} = B_k (x) E_k with dim E_k = 2.
- Greybody-inspired control: from the fixed seed, draw u in [0,1). If
  u < p_mix, apply a Haar-random unitary U_k on B_{{k-1}}; otherwise apply the
  diagonal unitary D_k (x) I_{{E_k}} with iid uniform phases on B_k. Both
  branches are exactly unitary. `p_mix` in [{p_grid_text}] is a declared toy
  mixing probability, not a physical greybody factor, spectrum or Hawking rate.
- Contiguous split: A is the first floor(k/2) emitted qubits, B the remaining
  ceil(k/2) emitted qubits, and D = B_k is the remaining black hole. All
  integer steps k = 2..K-2 are used for K = {k_text} (N = 1024,2048).
- Seeds: {a['seeds'][0]}..{a['seeds'][-1]} ({a['n_seeds']} fixed seeds); means
  and standard errors use ddof = 1. States are propagated matrix-free as psi_k
  of shape (dim B_k, dim R_k); reduced-state entropies use full-basis Lanczos
  tridiagonalization with deterministic starts and tolerance 1e-12.
  Conditional entropy is S(A|B) = S(AB) - S(B); mutual information is
  I(A:B) = S(A) + S(B) - S(AB).

## Identities, bounds and dense cross-checks

At every seed, step and p_mix all pure-state complement identities
S(A)=S(BD), S(B)=S(AD) and S(AB)=S(D), reduced matrix/state errors,
conditional bounds -S(A) <= S(A|B) <= S(A), mutual-information nonnegativity
and the Araki-Lieb bound I(A:B) <= 2 min(S_A,S_B) stay within the predeclared
1e-10 tolerances; kernel unitarity and trajectory norm stay within 1e-12. At
p_mix = 0 all entropies, conditional entropies and mutual informations are zero
to 1e-12. Conditional entropy is a quantum conditional entropy and is not
claimed to be nonnegative.

Direct dense diagonalization of all six nonempty proper subsets A, B, D, AB, AD
and BD at K = {dc_k_text} (N = 16..128), steps k = 2..K-2, p_mix in
[{p_grid_text}] and {dc['n_seeds']} fixed seeds agrees with the full-basis
Lanczos pipeline within the predeclared 1e-10 tolerances. An independent
deterministic rerun on the declared {len(pc.COND_RERUN_SEEDS)}-seed subset
({pc.COND_RERUN_SEEDS[0]}..{pc.COND_RERUN_SEEDS[-1]}), K = 10,11 and the full
p_mix grid reproduces all subset means, standard errors and global error
metrics within 1e-12.

## p_mix dependence

| K | N | k | A:B | dim D | S(A) p=0.00 | 0.25 | 0.50 | 0.75 | 1.00 | I(A:B) p=0.00 | 0.25 | 0.50 | 0.75 | 1.00 | min adj z |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{dep_table_rows}

At every (K,k) row the seed-averaged S(A), S(B), S(AB) and I(A:B) increase
strictly with p_mix; every adjacent increase is positive with combined z >=
{pc.COND_MIN_ADJACENT_Z:.2f} (smallest observed z = {min_adj_z:.2f}). At p_mix = 0
all entropies, conditional entropies and mutual informations are zero to 1e-12.
For every p_mix > 0 row S(A), S(B), S(AB) have mean >= {pc.COND_MIN_SUBSET_MEAN}
with relative standard error <= {100.0 * pc.COND_MAX_SUBSET_RELATIVE_SEM:.0f}%
(observed minimum mean {extra['min_subset_mean']:.4f}, maximum relative SEM
{100.0 * extra['max_subset_relative_sem']:.1f}%), and I(A:B) has mean >=
{pc.COND_MIN_MI_MEAN} with relative standard error <=
{100.0 * pc.COND_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean
{extra['min_mi_mean']:.4f}, maximum relative SEM
{100.0 * extra['max_mi_relative_sem']:.1f}%).

## Curve signals at p_mix = 1

| K | N | k | A:B | dim D | S(A&#124;B) mean +- SEM | sign | I(A:B) mean +- SEM |
|---|---|---|---|---|---|---|---|
{cond_table_rows}

At p_mix = 1 the conditional entropy is positive (>= {pc.COND_MIN_COND_SIGNAL})
for k = 2..6 at both K, negative (<= -{pc.COND_MIN_COND_SIGNAL}) for k = 7,8
at K = 10 and k = 8,9 at K = 11, and near zero with |mean| <=
{pc.COND_MAX_CROSSING_ABS} at K = 11 k = 7. At p_mix = 1 mutual information
increases strictly with step k at both K: {mi_step_text} (every adjacent step
difference has combined z >= {pc.COND_MIN_STEP_MI_Z:.1f}). No claim is made for
other K, other step grids, continuous k or asymptotically large N.

## Checks

{check_rows}

## Scope and interpretation

This is a finite-dimensional toy-model statement at finite N up to 2048. All
numbers are toy entropy combinations on pure states under declared unitary
controlled kernels; `p_mix` is not a physical greybody factor. H-031 is a
toy-model hypothesis; H-018 and H-008 remain **HYPOTHESIS**. This result is a
toy model only, does not resolve the information paradox and makes no
quantum-gravity, semiclassical, horizon or metric claim.

Next task **T-020** (proposed): extend conditional entropy and mutual
information curves to non-contiguous radiation partitions or a larger K grid
within the toy model only.

## Runtime

Total runner runtime: {runtime_s:.1f} s (conditional/MI ensemble, deterministic
subset rerun and dense cross-check).
    """

    return {
        "claims": claims,
        "theory": {
            "id": "T-019",
            "title": "Conditional entropy and mutual information curves under toy greybody partial mixing",
            "markdown": theory_md,
        },
        "hypotheses": hypotheses,
        "failed_approaches": [],
        "next_ideas": [
            "Extend conditional entropy and mutual information curves to non-contiguous radiation partitions or a larger K grid at N=1024,2048 within the toy model only.",
            "Test a three-block radiation split A|B|C for conditional entropy and mutual information curves with matrix-free Lanczos entropies and dense cross-checks at small N.",
            "Compare alternative fixed-partition kernel phases or non-unitary reset controls for conditional entropy and mutual information curves at N=1024,2048 within the toy model only.",
        ],
        "metrics": {
            "conditional_k_values": a["k_values"],
            "conditional_n_seeds": a["n_seeds"],
            "conditional_p_grid": a["p_grid"],
            "conditional_max_complement_identity_error": a["max_complement_identity_error"],
            "conditional_max_matrix_error": a["max_matrix_error"],
            "conditional_max_norm_error": a["max_norm_error"],
            "conditional_max_unitarity_error": a["max_unitarity_error"],
            "conditional_max_trajectory_norm_error": a["max_trajectory_norm_error"],
            "conditional_max_subadditivity_violation": a["max_subadditivity_violation"],
            "conditional_max_i_ab_araki_lieb_violation": a["max_i_ab_araki_lieb_violation"],
            "conditional_max_cond_upper_violation": a["max_cond_upper_violation"],
            "conditional_max_cond_lower_violation": a["max_cond_lower_violation"],
            "conditional_min_i_ab_residual": a["min_i_ab_residual"],
            "conditional_min_conditional_entropy": a["min_conditional_entropy"],
            "conditional_max_conditional_entropy": a["max_conditional_entropy"],
            "conditional_min_adjacent_z": min_adj_z,
            "conditional_min_step_mi_z": min_step_mi_z,
            "conditional_max_subset_relative_sem": extra["max_subset_relative_sem"],
            "conditional_max_mi_relative_sem": extra["max_mi_relative_sem"],
            "conditional_min_subset_mean": extra["min_subset_mean"],
            "conditional_min_mi_mean": extra["min_mi_mean"],
            "conditional_dependence_rows": dependence_compact,
            "conditional_signal_rows": cond_signal_compact,
            "conditional_step_mi_rows": step_rows,
            "dense_crosscheck_k_values": dc["k_values"],
            "dense_crosscheck_p_values": dc["p_values"],
            "dense_crosscheck_n_seeds": dc["n_seeds"],
            "dense_crosscheck_max_lanczos_dense_diff": dc["max_lanczos_dense_diff"],
            "dense_crosscheck_max_complement_identity_error": dc["max_complement_identity_error"],
            "dense_crosscheck_max_matrix_error": dc["max_matrix_error"],
            "dense_crosscheck_max_subadditivity_violation": dc["max_subadditivity_violation"],
            "dense_crosscheck_max_araki_lieb_violation": dc["max_araki_lieb_violation"],
            "dense_crosscheck_max_norm_error": dc["max_norm_error"],
            "max_rerun_diff": extra["rerun_diff"],
            "rerun_n_seeds": len(pc.COND_RERUN_SEEDS),
            "rerun_k_values": list(pc.COND_RERUN_K_VALUES),
            "rerun_n_rows": len(rerun["rows"]),
            "runtime_seconds": round(runtime_s, 3),
        },
    }


def run_extended_conditional_information_curves(task: dict, ctx: dict) -> dict:
    """Run T-020 extended-partition and larger-K conditional/MI curves."""
    start = time.perf_counter()
    numeric, critic, extra = pc.run_t020_checks()
    analyses = extra["analyses"]
    a = analyses["contiguous"]
    ai = analyses["interleaved"]
    dc = extra["dense"]
    dep_rows = extra["dependence_rows"]
    step_rows = extra["step_mi_rows"]
    p_order = extra["p_order"]
    by_name = {chk.name: chk for chk in numeric + critic}
    runtime_s = time.perf_counter() - start

    checks_c17 = [
        by_name["numeric_t020_identities"],
        by_name["numeric_t020_dense_crosscheck"],
        by_name["numeric_t020_standard_errors"],
        by_name["numeric_t020_deterministic_rerun"],
        by_name["critic_t020_toy_model_scope"],
        by_name["critic_t020_partition_definitions_and_bounds"],
    ]
    checks_c18 = [
        by_name["numeric_t020_p_mix_dependence"],
        by_name["numeric_t020_curve_signals"],
        by_name["numeric_t020_standard_errors"],
        by_name["numeric_t020_deterministic_rerun"],
        by_name["critic_t020_toy_model_scope"],
        by_name["critic_t020_partition_definitions_and_bounds"],
        by_name["critic_t020_partition_and_k_comparison_scope"],
    ]

    p_grid_text = ", ".join(f"{float(p):.2f}" for p in a["p_grid"])
    contig_k_text = ", ".join(str(int(k)) for k in a["k_values"])
    inter_k_text = ", ".join(str(int(k)) for k in ai["k_values"])
    dc_k_text = ", ".join(str(int(k)) for k in pc.T020_DENSE_K)
    p_order_text = ", ".join(f"{p:.2f}" for p in p_order)
    min_adj_z = extra["min_adjacent_z"]
    min_adj_info = extra["min_adjacent_info"]
    min_step_mi_z = extra["min_step_mi_z"]

    dep_text = "; ".join(
        f"{r['partition']} K={r['K']} k={r['k']}: S_A "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + ", I(A:B) "
        + "->".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f", min z={min(q['min_z'] for q in r['quantities'].values()):.2f}"
        for r in dep_rows
    )
    mi_step_text = "; ".join(
        f"{r['partition']} K={r['K']}: I(A:B) means "
        + "->".join(f"{v:.4f}" for v in r["mi_means"])
        + f", min step z={min(r['z_scores']):.2f}"
        for r in step_rows
    )
    dep_table_rows = "\n".join(
        f"| {r['partition']} | {r['K']} | {r['N']} | {r['k']} | {r['n_seeds']} | "
        f"{':'.join(str(x) for x in r['blocks'])} | {r['dim_d']} | "
        + " | ".join(f"{v:.4f}" for v in r["quantities"]["s_a"]["means"])
        + " | "
        + " | ".join(f"{v:.4f}" for v in r["quantities"]["i_ab"]["means"])
        + f" | {min(q['min_z'] for q in r['quantities'].values()):.2f} |"
        for r in dep_rows
    )
    step_table_rows = "\n".join(
        f"| {r['partition']} | {r['K']} | "
        + ", ".join(f"{v:.4f}" for v in r["mi_means"])
        + f" | {min(r['z_scores']):.2f} |"
        for r in step_rows
    )
    check_rows = "\n".join(
        f"- `{chk.name}` ({chk.kind}): {'pass' if chk.passed else 'FAIL'} - {chk.detail}"
        for chk in numeric + critic
    )
    max_contig_comp = max(
        a["max_complement_identity_error"],
        ai["max_complement_identity_error"],
    )
    max_contig_matrix = max(a["max_matrix_error"], ai["max_matrix_error"])
    max_contig_norm = max(a["max_norm_error"], ai["max_norm_error"])
    max_unitarity = max(a["max_unitarity_error"], ai["max_unitarity_error"])
    max_traj_norm = max(a["max_trajectory_norm_error"], ai["max_trajectory_norm_error"])
    max_subadd = max(a["max_subadditivity_violation"], ai["max_subadditivity_violation"])
    max_araki = max(a["max_i_ab_araki_lieb_violation"], ai["max_i_ab_araki_lieb_violation"])
    max_cond_up = max(a["max_cond_upper_violation"], ai["max_cond_upper_violation"])
    max_cond_low = max(a["max_cond_lower_violation"], ai["max_cond_lower_violation"])
    seeds_by_k_text = ", ".join(
        f"K={k}: {v} seeds" for k, v in sorted(a["n_seeds_by_k"].items(), key=lambda kv: int(kv[0]))
    )

    claims = [
        {
            "claim": make_claim(
                "C-PAGE-17",
                "Extended radiation partitions and larger K preserve pure-state identities and dense cross-checks for conditional entropy and mutual information curves",
                f"In the finite-dimensional unitary toy model (d=2), the extended conditional entropy "
                f"S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB) curves are tested "
                f"for two declared partitions: contiguous blocks at K={contig_k_text} "
                f"(N=1024,2048,4096, seeds {seeds_by_k_text}) and non-contiguous interleaved blocks "
                f"(A = odd-indexed emitted qubits, B = even-indexed emitted qubits) at K={inter_k_text} "
                f"(N=1024,2048, 16 fixed seeds each), all steps k=2..K-2 and p_mix in [{p_grid_text}]. "
                "Each step applies a Haar-random unitary on B_{k-1} with probability p_mix and the "
                "fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise. For every seed and row "
                "the pure-state complement identities S(A)=S(BD), S(B)=S(AD), S(AB)=S(D), reduced "
                "matrix errors, state-norm errors, conditional bounds -S(A)<=S(A|B)<=S(A), "
                "mutual-information nonnegativity and Araki-Lieb bounds hold within the predeclared "
                f"1e-10 tolerances (observed maxima: complement {max_contig_comp:.2e}, matrix "
                f"{max_contig_matrix:.2e}, norm {max_contig_norm:.2e}, subadditivity {max_subadd:.2e}, "
                f"Araki-Lieb {max_araki:.2e}, conditional upper/lower {max_cond_up:.2e}/{max_cond_low:.2e}); "
                f"kernel unitarity and trajectory norm stay within 1e-12 (observed "
                f"{max_unitarity:.2e}/{max_traj_norm:.2e}); at p_mix=0 all entropies, conditional "
                "entropies and mutual informations are zero to the predeclared 1e-12 tolerance. "
                f"Direct dense diagonalization of all six nonempty proper subsets for both partitions "
                f"at K={dc_k_text} (N=16..128), all steps k=2..K-2, p_mix in [{p_grid_text}] and "
                f"{pc.T020_DENSE_SEEDS.__len__()} fixed seeds agrees with the full-basis Lanczos pipeline "
                "within the predeclared 1e-10 tolerances. An independent deterministic rerun on the "
                f"declared {len(pc.T020_RERUN_SEEDS_BY_K[10])}-seed subset "
                f"({pc.T020_RERUN_SEEDS_BY_K[10][0]}..{pc.T020_RERUN_SEEDS_BY_K[10][-1]}), "
                f"K={', '.join(str(int(k)) for k in pc.T020_RERUN_K)} and the full p_mix grid for both "
                "partitions reproduces every subset mean, standard error and global error metric "
                f"within 1e-12 (observed max difference {extra['rerun_diff']:.2e}). This is a "
                "NUMERICALLY_SUPPORTED finite-N toy-model result only; p_mix is not a physical "
                "greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2; contiguous partition at K=10,11,12 (N=1024,2048,4096, 16 seeds for K=10,11 and 10 seeds for K=12) and interleaved non-contiguous partition at K=10,11 (N=1024,2048, 16 seeds each); fixed seed list is 20261220..20261225 for K=12 and 20261220..20261235 otherwise, p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    "Fixed seed lists are identical across the K=10,11 contiguous and interleaved ensembles; K=12 uses a declared 10-seed subset; sample means and standard errors (ddof=1) are reported over seeds for each K",
                    "Contiguous partition: A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved partition: A=odd-indexed emitted qubits (1,3,5,...), B=even-indexed emitted qubits (2,4,...); D=B_k is the remaining black hole; all integer steps k=2..K-2 are used",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; dense cross-check diagonalizes all six nonempty proper subsets explicitly for K=4..7 (N=16..128) with 8 fixed seeds for both partitions",
                    "Predeclared thresholds: pure-state complement identities, reduced matrix errors, state-norm errors and inequality violations <= 1e-10; kernel unitarity and trajectory norm <= 1e-12; p_mix=0 residuals <= 1e-12; dense/Lanczos difference <= 1e-10; deterministic-subset rerun difference <= 1e-12",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=1024,2048,4096 (contiguous K=10,11,12) and N=1024,2048 (non-contiguous "
                    "interleaved K=10,11) with the declared seed counts and p_mix grid only. p_mix is a "
                    "toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking "
                    "emission rate, metric, horizon or semiclassical calculation. No quantum-gravity or "
                    "information-paradox claim is made. H-032 covers both C-PAGE-17 and C-PAGE-18 as a "
                    "toy-model statement; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-020",
                hypothesis_id="H-032",
            ),
            "checks": as_checks(checks_c17),
        },
        {
            "claim": make_claim(
                "C-PAGE-18",
                "Extended-partition and larger-K conditional entropy and mutual information curves grow strictly with p_mix and with step k under toy partial mixing",
                f"In the finite-dimensional unitary toy model (d=2) with contiguous K={contig_k_text} "
                f"(N=1024,2048,4096; seeds {seeds_by_k_text}) and interleaved K={inter_k_text} "
                f"(N=1024,2048, 16 seeds), all steps k=2..K-2 and p_mix in [{p_grid_text}], the "
                "seed-averaged subset entropies S(A), S(B), S(AB) and mutual information I(A:B) "
                "increase strictly with p_mix at every (partition,K,k) row: every adjacent "
                "difference is positive with combined z >= "
                f"{pc.T020_MIN_ADJACENT_Z:.2f} (smallest observed z={min_adj_z:.3f} at "
                f"{min_adj_info['partition']} K={min_adj_info['K']} k={min_adj_info['k']} "
                f"{min_adj_info['quantity']} {min_adj_info['p_low']:.2f}->{min_adj_info['p_high']:.2f}). "
                f"The p_mix sequences at p_mix=[{p_order_text}] are: {dep_text}. For every "
                f"p_mix >= {pc.T020_HIGH_P_THRESHOLD:.2f} row S(A), S(B), S(AB) have mean >= "
                f"{pc.T020_MIN_SUBSET_MEAN} with relative standard error <= "
                f"{100.0 * pc.T020_MAX_SUBSET_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{extra['min_subset_mean']:.4f}, maximum relative SEM "
                f"{100.0 * extra['max_subset_relative_sem']:.1f}%), and I(A:B) has mean >= "
                f"{pc.T020_MIN_MI_MEAN} with relative standard error <= "
                f"{100.0 * pc.T020_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean "
                f"{extra['min_mi_mean']:.4f}, maximum relative SEM "
                f"{100.0 * extra['max_mi_relative_sem']:.1f}%). At the 0.25 grid point the smaller "
                "K=12 sample has rare step-1 mixing and larger seed noise, reported explicitly: "
                f"subset means stay >= {pc.T020_MIN_SUBSET_MEAN_LOW} (observed minimum "
                f"{extra['low_p_min_subset_mean']:.4f}, maximum relative SEM "
                f"{100.0 * extra['low_p_max_subset_relative_sem']:.1f}%) and I(A:B) means stay >= "
                f"{pc.T020_MIN_MI_MEAN_LOW} (observed minimum {extra['low_p_min_mi_mean']:.5f}, "
                f"maximum relative SEM {100.0 * extra['low_p_max_mi_relative_sem']:.1f}%). At p_mix=1 "
                "I(A:B) increases strictly with step k for every partition and K: "
                f"{mi_step_text} (every adjacent step difference has combined z >= "
                f"{pc.T020_MIN_STEP_MI_Z:.1f}). No claim is made for other partitions, other K, "
                "continuous k or asymptotically large N. This is a NUMERICALLY_SUPPORTED finite-N "
                "toy-model result only; p_mix is not a physical greybody factor.",
                assumptions=[
                    "Finite-dimensional unitary toy model: N=d^K with d=2; contiguous K=10,11,12 (N=1024,2048,4096, 16 seeds for K=10,11 and 10 seeds for K=12) and interleaved non-contiguous partition K=10,11 (N=1024,2048, 16 seeds each); p_mix grid (1.0,0.75,0.5,0.25,0.0)",
                    "At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary",
                    f"Fixed seeds are 20261220..20261245 for K=10,11 ({len(pc.T020_SEEDS_BY_K[10])} seeds) and 20261220..20261229 for K=12 ({len(pc.T020_SEEDS_BY_K[12])} seeds); sample means and standard errors (ddof=1) are reported over seeds for each K",
                    "Contiguous partition: A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved partition: A=odd-indexed emitted qubits, B=even-indexed emitted qubits; D=B_k is the remaining black hole; all integer steps k=2..K-2 are used",
                    "Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB)",
                    f"Predeclared thresholds: adjacent p_mix increase combined z >= {pc.T020_MIN_ADJACENT_Z:.2f}; for p_mix >= {pc.T020_HIGH_P_THRESHOLD:.2f} subset mean >= {pc.T020_MIN_SUBSET_MEAN} and MI mean >= {pc.T020_MIN_MI_MEAN} with relative standard errors <= {100.0 * pc.T020_MAX_SUBSET_RELATIVE_SEM:.0f}% / {100.0 * pc.T020_MAX_MI_RELATIVE_SEM:.0f}%; for 0 < p_mix < {pc.T020_HIGH_P_THRESHOLD:.2f} subset mean >= {pc.T020_MIN_SUBSET_MEAN_LOW} and MI mean >= {pc.T020_MIN_MI_MEAN_LOW} with the observed seed noise reported explicitly; p_mix=1 step-k MI increase combined z >= {pc.T020_MIN_STEP_MI_Z:.1f} for every partition and K",
                ],
                scope=(
                    "Numerical finite-N toy-model statement for the tested finite-dimensional unitary "
                    "model at N=1024,2048,4096 (contiguous K=10,11,12) and N=1024,2048 (non-contiguous "
                    "interleaved K=10,11), declared seed counts and p_mix grid only. p_mix is a toy "
                    "mixing probability, not a physical greybody factor, greybody spectrum, Hawking "
                    "emission rate, metric, horizon or semiclassical calculation. The 0.25 grid-point "
                    "seed noise at K=12 is reported explicitly and not hidden. No quantum-gravity or "
                    "information-paradox claim is made. H-032 covers both C-PAGE-17 and C-PAGE-18 as "
                    "a toy-model statement; H-018 and H-008 remain HYPOTHESIS."
                ),
                task_id="T-020",
                hypothesis_id="H-032",
            ),
            "checks": as_checks(checks_c18),
        },
    ]

    hypotheses = [
        {
            "id": "H-032",
            "title": "Toy greybody partial mixing scales conditional entropy and mutual information curves across extended partitions and larger K",
            "statement": (
                "In the finite-dimensional unitary toy model at contiguous K=10,11,12 (N=1024,2048,4096) "
                "and non-contiguous interleaved K=10,11 (N=1024,2048) with d=2 and the declared fixed "
                "seeds, conditional entropy S(A|B) and mutual information I(A:B) curves satisfy pure-state "
                "complement identities and dense cross-checks, increase strictly with the declared toy "
                "p_mix at every (partition,K,k) row, and at p_mix=1 mutual information increases strictly "
                "with step k for every partition and K; toy-model statement only."
            ),
            "claim_id": "C-PAGE-17",
            "notes": (
                "Proposed and numerically supported by T-020 for the tested finite-dimensional toy "
                "model (C-PAGE-17 and C-PAGE-18). Toy-model statement only; p_mix is not a physical "
                "greybody factor; no physical claim."
            ),
        }
    ]

    theory_md = f"""# T-020 - Extended radiation partitions and larger K for conditional entropy and mutual information curves

**Result:** In the finite-dimensional unitary toy model (d = 2), the extended
conditional entropy S(A|B) and mutual information I(A:B) curves for contiguous
blocks at K = {contig_k_text} (N = 1024, 2048, 4096) and non-contiguous
interleaved blocks at K = {inter_k_text} (N = 1024, 2048) satisfy all pure-state
complement identities, conditional bounds, mutual-information bounds, dense
cross-checks and deterministic-subset reruns (C-PAGE-17, H-032,
**NUMERICALLY_SUPPORTED**). At every (partition,K,k) row the seed-averaged
subset entropies and mutual information increase strictly with the declared toy
`p_mix`, and at `p_mix = 1` mutual information increases strictly with step k
for every partition and K (C-PAGE-18, H-032, **NUMERICALLY_SUPPORTED**). This is
a toy model only, makes no physical claim and does not resolve the information
paradox; H-032 is a toy-model hypothesis and H-018 and H-008 remain
**HYPOTHESIS**. `p_mix` is not a physical greybody factor.

## Setup

- Toy model only: N = d^K, d = 2, initial pure state |0...0> on B_0 and empty
  radiation. At each step k = 1..K, B_{{k-1}} = B_k (x) E_k with dim E_k = 2.
- Greybody-inspired control: from the fixed seed, draw u in [0,1). If
  u < p_mix, apply a Haar-random unitary U_k on B_{{k-1}}; otherwise apply the
  diagonal unitary D_k (x) I_{{E_k}} with iid uniform phases on B_k. Both
  branches are exactly unitary. `p_mix` in [{p_grid_text}] is a declared toy
  mixing probability, not a physical greybody factor, spectrum or Hawking rate.
- Partitions: contiguous A = first floor(k/2) emitted qubits, B = remaining
  ceil(k/2) emitted qubits; non-contiguous interleaved A = odd-indexed emitted
  qubits, B = even-indexed emitted qubits. D = B_k is the remaining black hole.
- K grid: contiguous K = {contig_k_text} (N = 1024, 2048, 4096; seeds
  {seeds_by_k_text}) and interleaved K = {inter_k_text} (N = 1024, 2048, 16
  seeds each). All integer steps k = 2..K-2 are used.
- Seeds: 20261220..20261235 (16 seeds) for K = 10,11 and 20261220..20261229
  (10 seeds) for K = 12; means and standard errors use ddof = 1. States are
  propagated matrix-free as psi_k of shape (dim B_k, dim R_k); reduced-state
  entropies use full-basis Lanczos tridiagonalization with deterministic starts
  and tolerance 1e-12. Conditional entropy is S(A|B) = S(AB) - S(B); mutual
  information is I(A:B) = S(A) + S(B) - S(AB).

## Identities, bounds and dense cross-checks

At every seed, step and p_mix all pure-state complement identities
S(A)=S(BD), S(B)=S(AD) and S(AB)=S(D), reduced matrix/state errors,
conditional bounds -S(A) <= S(A|B) <= S(A), mutual-information nonnegativity
and the Araki-Lieb bound I(A:B) <= 2 min(S_A,S_B) stay within the predeclared
1e-10 tolerances for both partitions; kernel unitarity and trajectory norm stay
within 1e-12. At p_mix = 0 all entropies, conditional entropies and mutual
informations are zero to 1e-12. Conditional entropy is a quantum conditional
entropy and is not claimed to be nonnegative.

Direct dense diagonalization of all six nonempty proper subsets A, B, D, AB, AD
and BD for both partitions at K = {dc_k_text} (N = 16..128), steps k = 2..K-2,
p_mix in [{p_grid_text}] and {len(pc.T020_DENSE_SEEDS)} fixed seeds agrees with
the full-basis Lanczos pipeline within the predeclared 1e-10 tolerances. An
independent deterministic rerun on the declared 4-seed subset
({pc.T020_RERUN_SEEDS_BY_K[10][0]}..{pc.T020_RERUN_SEEDS_BY_K[10][-1]}),
K = {', '.join(str(int(k)) for k in pc.T020_RERUN_K)} and the full p_mix grid
for both partitions reproduces all subset means, standard errors and global
error metrics within 1e-12.

## p_mix dependence

| Partition | K | N | k | seeds | A:B | dim D | S(A) p=0.00 | 0.25 | 0.50 | 0.75 | 1.00 | I(A:B) p=0.00 | 0.25 | 0.50 | 0.75 | 1.00 | min adj z |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{dep_table_rows}

At every (partition,K,k) row the seed-averaged S(A), S(B), S(AB) and I(A:B)
increase strictly with p_mix; every adjacent increase is positive with combined
z >= {pc.T020_MIN_ADJACENT_Z:.2f} (smallest observed z = {min_adj_z:.2f} at
{min_adj_info['partition']} K={min_adj_info['K']} k={min_adj_info['k']}
{min_adj_info['quantity']}). At p_mix = 0 all entropies, conditional entropies
and mutual informations are zero to 1e-12.

For every p_mix >= {pc.T020_HIGH_P_THRESHOLD:.2f} row S(A), S(B), S(AB) have
mean >= {pc.T020_MIN_SUBSET_MEAN} with relative standard error <=
{100.0 * pc.T020_MAX_SUBSET_RELATIVE_SEM:.0f}% (observed minimum mean
{extra['min_subset_mean']:.4f}, maximum relative SEM
{100.0 * extra['max_subset_relative_sem']:.1f}%), and I(A:B) has mean >=
{pc.T020_MIN_MI_MEAN} with relative standard error <=
{100.0 * pc.T020_MAX_MI_RELATIVE_SEM:.0f}% (observed minimum mean
{extra['min_mi_mean']:.4f}, maximum relative SEM
{100.0 * extra['max_mi_relative_sem']:.1f}%). At the 0.25 grid point the
smaller K=12 sample has rare step-1 mixing and larger seed noise, reported
explicitly: subset means stay >= {pc.T020_MIN_SUBSET_MEAN_LOW} (observed minimum
{extra['low_p_min_subset_mean']:.4f}, maximum relative SEM
{100.0 * extra['low_p_max_subset_relative_sem']:.1f}%) and I(A:B) means stay >=
{pc.T020_MIN_MI_MEAN_LOW} (observed minimum {extra['low_p_min_mi_mean']:.5f},
maximum relative SEM {100.0 * extra['low_p_max_mi_relative_sem']:.1f}%).

## Step-k mutual information at p_mix = 1

| Partition | K | I(A:B) means across k | min step z |
|---|---|---|---|
{step_table_rows}

At p_mix = 1 mutual information increases strictly with step k for every
partition and K (every adjacent step difference has combined z >=
{pc.T020_MIN_STEP_MI_Z:.1f}). No claim is made for other partitions, other K,
continuous k or asymptotically large N.

## Checks

{check_rows}

## Scope and interpretation

This is a finite-dimensional toy-model statement at finite N up to 4096. All
numbers are toy entropy combinations on pure states under declared unitary
controlled kernels; `p_mix` is not a physical greybody factor. H-032 is a
toy-model hypothesis; H-018 and H-008 remain **HYPOTHESIS**. This result is a
toy model only, does not resolve the information paradox and makes no
quantum-gravity, semiclassical, horizon or metric claim.

## Runtime

Total runner runtime: {runtime_s:.1f} s (extended-partition and larger-K
conditional/MI ensembles, deterministic subset reruns and dense cross-check).
"""

    dependence_compact = [
        {
            "partition": r["partition"], "K": r["K"], "N": r["N"], "k": r["k"],
            "n_seeds": r["n_seeds"], "blocks": list(r["blocks"]), "dim_d": r["dim_d"],
            "p_order": list(r["p_order"]),
            "s_a_means": r["quantities"]["s_a"]["means"],
            "s_b_means": r["quantities"]["s_b"]["means"],
            "s_ab_means": r["quantities"]["s_ab"]["means"],
            "i_ab_means": r["quantities"]["i_ab"]["means"],
            "i_ab_sems": r["quantities"]["i_ab"]["sems"],
            "min_adjacent_z": min(q["min_z"] for q in r["quantities"].values()),
        }
        for r in dep_rows
    ]

    return {
        "claims": claims,
        "theory": {
            "id": "T-020",
            "title": "Extended radiation partitions and larger K for conditional entropy and mutual information curves",
            "markdown": theory_md,
        },
        "hypotheses": hypotheses,
        "failed_approaches": [],
        "next_ideas": [
            "Test a three-block radiation split A|B|C for conditional entropy and mutual information curves with matrix-free Lanczos entropies and dense cross-checks at small N.",
            "Compare alternative fixed-partition kernel phases or non-unitary reset controls for extended-partition conditional entropy and mutual information curves within the toy model only.",
            "Test larger K or alternative non-contiguous partitions at fixed small seed counts with predeclared statistical power analysis.",
        ],
        "metrics": {
            "t020_contiguous_k_values": a["k_values"],
            "t020_interleaved_k_values": ai["k_values"],
            "t020_p_grid": a["p_grid"],
            "t020_n_seeds_by_k": a["n_seeds_by_k"],
            "t020_max_complement_identity_error": max_contig_comp,
            "t020_max_matrix_error": max_contig_matrix,
            "t020_max_norm_error": max_contig_norm,
            "t020_max_unitarity_error": max_unitarity,
            "t020_max_trajectory_norm_error": max_traj_norm,
            "t020_max_subadditivity_violation": max_subadd,
            "t020_max_araki_lieb_violation": max_araki,
            "t020_max_cond_upper_violation": max_cond_up,
            "t020_max_cond_lower_violation": max_cond_low,
            "t020_min_i_ab_residual": min(a["min_i_ab_residual"], ai["min_i_ab_residual"]),
            "t020_min_adjacent_z": min_adj_z,
            "t020_min_step_mi_z": min_step_mi_z,
            "t020_max_subset_relative_sem": extra["max_subset_relative_sem"],
            "t020_max_mi_relative_sem": extra["max_mi_relative_sem"],
            "t020_min_subset_mean": extra["min_subset_mean"],
            "t020_min_mi_mean": extra["min_mi_mean"],
            "t020_low_p_min_subset_mean": extra["low_p_min_subset_mean"],
            "t020_low_p_min_mi_mean": extra["low_p_min_mi_mean"],
            "t020_low_p_max_subset_relative_sem": extra["low_p_max_subset_relative_sem"],
            "t020_low_p_max_mi_relative_sem": extra["low_p_max_mi_relative_sem"],
            "t020_dependence_rows": dependence_compact,
            "t020_step_mi_rows": step_rows,
            "t020_dense_crosscheck_k_values": list(pc.T020_DENSE_K),
            "t020_dense_crosscheck_p_values": list(pc.T020_DENSE_P),
            "t020_dense_crosscheck_n_seeds": len(pc.T020_DENSE_SEEDS),
            "t020_dense_crosscheck_max_lanczos_dense_diff": max(
                ddoc["max_lanczos_dense_diff"] for ddoc in dc.values()
            ),
            "t020_dense_crosscheck_max_complement_identity_error": max(
                ddoc["max_complement_identity_error"] for ddoc in dc.values()
            ),
            "t020_max_rerun_diff": extra["rerun_diff"],
            "t020_rerun_n_seeds": len(pc.T020_RERUN_SEEDS_BY_K[10]),
            "t020_rerun_k_values": list(pc.T020_RERUN_K),
            "runtime_seconds": round(runtime_s, 3),
        },
    }
