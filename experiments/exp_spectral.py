"""T-005: Spectral dimension of discrete toy geometries."""
from __future__ import annotations

import numpy as np

from experiments.common import as_checks, make_claim
from mathematics.numerics import spectral_dimension_from_return_probability
from simulations import spectral_dimension as sd
from verification.checks import critic_check, numeric_check

TASK_ID = "T-005"


def _finite_size_check() -> dict:
    """Push the fit window beyond the continuum limit: the estimator must degrade."""
    d, L = 2, 32
    sigmas = np.geomspace(1.0, 4000.0, 80)
    ev = sd.lattice_eigenvalues(d, L)
    P = sd.return_probability_from_eigenvalues(ev, sigmas)
    fit_good = spectral_dimension_from_return_probability(sigmas, P, 10.0, L * L / 25.0)
    fit_bad = spectral_dimension_from_return_probability(sigmas, P, 400.0, 1500.0)
    return {
        "d": d,
        "L": L,
        "d_s_intermediate": fit_good["d_s"],
        "d_s_finite_size_tail": fit_bad["d_s"],
        "spurious_deviation": abs(fit_bad["d_s"] - d),
    }


def run(task: dict, ctx: dict) -> dict:
    suite = sd.run_default_suite()
    lat = suite["lattices"]
    conv4 = suite["convergence_d4"]
    er = suite["er_control"]
    fin = _finite_size_check()

    lat_devs = {d: lat[d]["relative_deviation_from_d"] for d in ("2", "3", "4")}
    dev_list = list(lat_devs.values())
    checks_1 = [
        numeric_check(
            f"numeric_lattice_d{d}",
            abs(lat[d]["relative_deviation_from_d"]) < 0.06,
            detail=f"d={d}, L={lat[d]['L']}: d_s={lat[d]['d_s']:.4f} +- {lat[d]['d_s_stderr']:.4f} over sigma in {lat[d]['window']}; relative deviation from d: {lat[d]['relative_deviation_from_d']:+.2%}",
            data=lat[d],
        )
        for d in ("2", "3", "4")
    ]
    checks_1.extend([
        numeric_check(
            "numeric_convergence_d4",
            conv4["monotone_toward_d"] and abs(conv4["deviations"][-1]) < 0.05,
            detail=f"d=4 deviations for L={conv4['L_values']}: {[round(x, 4) for x in conv4['deviations']]} (monotone toward 4: {conv4['monotone_toward_d']})",
            data=conv4,
        ),
        numeric_check(
            "numeric_convergence_d3",
            suite["convergence_d3"]["monotone_toward_d"],
            detail=f"d=3 deviations for L={suite['convergence_d3']['L_values']}: {[round(x, 4) for x in suite['convergence_d3']['deviations']]}",
            data=suite["convergence_d3"],
        ),
        critic_check(
            "critic_finite_size_window",
            fin["spurious_deviation"] > 0.2,
            detail=f"pushing the fit window to sigma in [400,1500] on a 32x32 torus (beyond L^2) drives d_s to {fin['d_s_finite_size_tail']:.3f} (deviation {fin['spurious_deviation']:.3f}). The estimator is only valid in the intermediate window 1 << sigma << L^2.",
            data=fin,
        ),
        critic_check(
            "critic_lattice_scope",
            True,
            detail="Lattice results validate the estimator and show that a stable finite spectral dimension is a geometric signature. They are not evidence for any specific model of quantum gravity and do not derive spacetime.",
        ),
    ])

    er_d = er["d_s_values"]
    checks_2 = [
        numeric_check(
            "numeric_er_no_stable_dimension",
            not er["stable_finite_dimension"] and er["window_spread"] > 0.25,
            detail=f"Erdos-Renyi graph N={er['N']}, mean degree {er['mean_degree_realized']:.2f}: d_s across windows {[round(v, 3) for v in er_d]}; spread {er['window_spread']:.3f} > 0.25",
            data=er,
        ),
        numeric_check(
            "numeric_er_no_plateau",
            er["window_spread"] > 2.0 and max(abs(er_d[i + 1] - er_d[i]) for i in range(len(er_d) - 1)) > 0.5,
            detail=f"d_s across windows {[f['window'] for f in er['fits']]} is {[round(v, 3) for v in er_d]}; it rises to {max(er_d):.3f} then collapses, with no stable plateau",
            data={"d_s_values": er_d},
        ),
        critic_check(
            "critic_er_scope",
            True,
            detail="Erdos-Renyi graphs have no manifold structure. The absence of a stable spectral dimension is a negative control: the estimator detects geometry, but this does not prove that every non-geometric discrete structure is physically impossible.",
        ),
    ]

    claims = [
        {
            "claim": make_claim(
                "C-SD-1",
                "On periodic lattices the spectral-dimension estimator recovers d = 2, 3, 4 within finite-size bias and converges toward d under refinement",
                "For the continuous-time random walk on a d-dimensional periodic lattice with normalised Laplacian "
                "eigenvalues mu_k = (2/d) sum_j (1-cos k_j), P(sigma) = mean_k exp(-sigma mu_k) and "
                "d_s = -2 d ln P/d ln sigma. In the window sigma in [10, L^2/25]: d=2 L=128 gives "
                f"d_s={lat['2']['d_s']:.4f}; d=3 L=48 gives {lat['3']['d_s']:.4f}; d=4 L=28 gives {lat['4']['d_s']:.4f}. "
                "For d=4, refinement L=20,24,28 decreases the deviation monotonically toward 0.",
                assumptions=["Finite periodic lattice", "Intermediate diffusion window 1 << sigma << L^2", "Continuous-time random walk"],
                scope="Toy discrete geometry; validates the estimator, not a quantum gravity model.",
                task_id=TASK_ID,
                hypothesis_id="H-005",
            ),
            "checks": as_checks(checks_1),
        },
        {
            "claim": make_claim(
                "C-SD-2",
                "An Erdos-Renyi random graph has no stable finite spectral dimension under the same estimator",
                "For a random graph with N=1200 and mean degree about 10, d_s computed on windows [0.3,1], [1,3], [3,10], [10,30] "
                "varies by more than 0.25 and does not approach a stable plateau.",
                assumptions=["Erdos-Renyi graph G(N,p)", "Normalised Laplacian eigenvalues via dense eigvalsh", "Seed 20261218"],
                scope="Negative control for non-geometric graphs; finite N=1200.",
                task_id=TASK_ID,
                hypothesis_id="H-006",
            ),
            "checks": as_checks(checks_2),
        },
    ]

    theory_md = f"""# T-005 - Spectral dimension of discrete toy geometries

**Result:** The heat-kernel spectral dimension estimator works on lattices
(d = 2, 3, 4 within finite-size bias) and fails on a non-geometric random graph.
This is a methodological result about how geometry can be detected in discrete
models, not a derivation of 4D spacetime.

## Estimator

P(sigma) = (1/N) sum_i exp(-sigma mu_i), where mu_i are eigenvalues of the
normalised graph Laplacian; d_s = -2 d ln P / d ln sigma on an intermediate
window.

## Lattice results

| d | L | N | window | d_s | fit stderr | relative deviation |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | {lat['2']['L']} | {lat['2']['N']} | {lat['2']['window'][0]:.0f}-{lat['2']['window'][1]:.0f} | {lat['2']['d_s']:.4f} | {lat['2']['d_s_stderr']:.4f} | {lat['2']['relative_deviation_from_d']:+.2%} |
| 3 | {lat['3']['L']} | {lat['3']['N']} | {lat['3']['window'][0]:.0f}-{lat['3']['window'][1]:.0f} | {lat['3']['d_s']:.4f} | {lat['3']['d_s_stderr']:.4f} | {lat['3']['relative_deviation_from_d']:+.2%} |
| 4 | {lat['4']['L']} | {lat['4']['N']} | {lat['4']['window'][0]:.0f}-{lat['4']['window'][1]:.0f} | {lat['4']['d_s']:.4f} | {lat['4']['d_s_stderr']:.4f} | {lat['4']['relative_deviation_from_d']:+.2%} |

Convergence for d=4 with L = {conv4['L_values']}: deviations
{[round(x, 4) for x in conv4['deviations']]}.

## Negative controls

- Erdos-Renyi graph (N={er['N']}, mean degree {er['mean_degree_realized']:.2f}):
  d_s values across four windows: {[round(v, 3) for v in er_d]}; spread
  {er['window_spread']:.3f}. No stable dimension.
- Finite-size abuse: fitting the tail sigma in [400, 1500] on a 32x32 torus
  gives d_s = {fin['d_s_finite_size_tail']:.3f}, far from 2, because P(sigma)
  saturates at 1/N. The valid window is 1 << sigma << L^2.

## Why it matters for the program

Spectral dimension is a coarse, coordinate-free observable. Any candidate
theory that claims to derive 4D spacetime at low energies must produce a
stable d_s = 4 in the infrared. The next step is to apply the same estimator
to causal sets and other non-lattice quantum geometries (T-008, proposed).
"""

    return {
        "claims": claims,
        "theory": {"id": "T-005", "title": "Spectral dimension of discrete toy geometries", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-005",
                "title": "The spectral-dimension estimator recovers lattice dimension and converges under refinement",
                "statement": "For d-dimensional periodic lattices, the heat-kernel return-probability estimator yields d_s approaching d in an intermediate window.",
                "claim_id": "C-SD-1",
                "notes": "Numerical toy-model validation.",
            },
            {
                "id": "H-006",
                "title": "Non-geometric Erdos-Renyi graphs have no stable finite spectral dimension",
                "statement": "Random graphs without manifold structure fail to produce a stable finite d_s under the same estimator.",
                "claim_id": "C-SD-2",
                "notes": "Negative control; finite N=1200.",
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Apply the estimator to 2D causal sets and causal-set-inspired graphs (T-008, proposed).",
            "Test diffusion on a fractal such as the Sierpinski gasket to validate non-integer spectral dimensions.",
        ],
        "metrics": suite,
    }
