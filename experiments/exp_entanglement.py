"""T-009: Entanglement first law in a finite-dimensional toy model.

Finite-dimensional bipartite toy systems (qubit-qubit 2x2 and qubit-qutrit
2x3) in a canonical thermal state. Verifies the first law of entanglement
entropy delta S_A = delta <K_A> for small perturbations, checks that the
remainder equals minus the relative entropy and scales quadratically, and maps
the amplitude where the linear relation fails. Toy quantum system only; no
holographic or gravitational claim.
"""
from __future__ import annotations

import time

from experiments.common import as_checks, make_claim
from physics import entanglement_first_law as efl
from verification.checks import critic_check

TASK_ID = "T-009"


def run(task: dict, ctx: dict) -> dict:
    start = time.perf_counter()
    symbolic_exact, numeric, extra = efl.run_checks()
    metrics = extra["metrics"]
    analysis = metrics["analysis"]
    curves = analysis["curves"]
    critic_scope = extra["critic"][0]
    critic_assumptions = extra["critic"][1]
    runtime_s = time.perf_counter() - start

    by_name = {c.name: c for c in symbolic_exact + numeric}

    # C-ENT-1: linear first law at small perturbation (numeric checks only).
    checks_c1 = [
        by_name["numeric_thermal_reference_states"],
        by_name["numeric_first_law_small_perturbation"],
        by_name["numeric_numerical_stability"],
        critic_scope,
        critic_assumptions,
    ]
    # C-ENT-2: remainder identity, quadratic scaling and failure-regime map.
    checks_c2 = [
        by_name["numeric_thermal_reference_states"],
        by_name["numeric_remainder_equals_minus_relative_entropy"],
        by_name["numeric_quadratic_remainder_scaling"],
        by_name["numeric_failure_regime_map"],
        by_name["numeric_numerical_stability"],
        critic_scope,
        critic_assumptions,
    ]
    # C-ENT-3: exact symbolic and rational statements.
    checks_c3 = [
        by_name["symbolic_remainder_equals_minus_relative_entropy"],
        by_name["symbolic_thermal_first_law_2x2"],
        by_name["exact_rational_thermal_2x2_and_2x3"],
        critic_scope,
        critic_assumptions,
    ]

    max_deriv = metrics["max_derivative_mismatch"]
    exp_min = metrics["exponent_min"]
    exp_max = metrics["exponent_max"]
    max_identity = metrics["max_identity_error"]
    min_eig = metrics["min_eigenvalue"]
    min_fail = metrics["min_eps_fail"]
    max_fail = metrics["max_eps_fail"]
    worst_fail_curve = max(curves, key=lambda c: c["rel_dev_at_eps_1"] or 0.0)

    claims = [
        {
            "claim": make_claim(
                "C-ENT-1",
                "Entanglement first law holds to first order for small perturbations of canonical thermal states in 2x2 and 2x3 toy systems",
                "For the bipartite finite-dimensional systems with dim A=2, dim B in {2,3} and fixed canonical "
                "thermal reference states rho_AB = exp(-beta H_AB)/Z (beta=1), the entanglement entropy change "
                "Delta S_A and the modular energy change Delta <K_A> = Tr[(rho_A(eps)-rho_A) K_A] with "
                "K_A = -ln rho_A agree to first order in the perturbation amplitude eps for all six tested curves: "
                "Hamiltonian perturbations H + eps V (two directions) and affine state mixing "
                "(1-eps) rho + eps sigma. With central-difference step 1e-5 the maximum relative mismatch "
                "|dS/deps - d<K>/deps| / max(|dS/deps|, |d<K>/deps|) is below the predeclared threshold 1e-4.",
                assumptions=[
                    "Finite-dimensional toy systems: A is a qubit (dim 2), B is a qubit or qutrit (dim 2 or 3)",
                    "Canonical thermal reference state rho_AB = exp(-beta H_AB)/Z with beta=1 and fixed real symmetric Hamiltonians H_AB given in physics/entanglement_first_law.py",
                    "Perturbation families: H_AB + eps V for two fixed directions V (eps > 0), and rho(eps) = (1-eps) rho_ref + eps sigma with sigma = exp(-beta(H+1.5 V1))/Z (0 <= eps <= 1)",
                    "Modular Hamiltonian K_A = -ln rho_A is evaluated once in the unperturbed reference state and held fixed while rho_A is perturbed",
                    "Derivative at eps=0 estimated by central finite differences with step 1e-5",
                ],
                scope=(
                    "Numerical statement about finite-dimensional toy systems, fixed Hamiltonians and fixed "
                    "perturbation directions at the tested amplitude range. It is not a general proof for arbitrary "
                    "states or perturbations and makes no holographic or gravitational claim."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-011",
            ),
            "checks": as_checks(checks_c1),
        },
        {
            "claim": make_claim(
                "C-ENT-2",
                "The entanglement first-law remainder equals minus the relative entropy, scales quadratically, and leaves the linear regime at mapped finite amplitudes",
                "For the same six toy-model curves, the remainder Delta S_A - Delta <K_A> equals the negative "
                "quantum relative entropy -S(rho_A(eps)||rho_A) on all sampled amplitudes within the "
                "predeclared 1e-10 threshold and is non-positive. Over eps in "
                f"{list(efl.EPS_FIT)} the log-log fits of |remainder| give exponents inside the predeclared "
                "acceptance range [1.8, 2.2] (consistent with 2). "
                "With the pre-declared failure criterion S(rho_A(eps)||rho_A) / |Delta <K_A>| >= 10%, every curve "
                f"leaves the linear regime: the first crossing amplitudes lie between {min_fail:g} and {max_fail:g} "
                f"(largest relative deviation at eps=1: {worst_fail_curve['rel_dev_at_eps_1']:.2f} for "
                f"{worst_fail_curve['name']}). Numerically the eigendecomposition residuals stay below "
                "the predeclared 1e-10 tolerance and the minimum sampled eigenvalue stays positive.",
                assumptions=[
                    "Same finite-dimensional toy systems, canonical thermal states and perturbation families as C-ENT-1",
                    "Identity Delta S_A - Delta <K_A> = -S(rho_A(eps)||rho_A) uses a full-rank reference reduced state and the fixed modular Hamiltonian K_A = -ln rho_A",
                    "Quadratic scaling tested on the pre-declared small-amplitude grid {1e-4, 3e-4, 1e-3, 3e-3}; acceptance range for the log-log exponent is [1.8, 2.2]",
                    "Failure regime criterion: relative deviation S(rho_A(eps)||rho_A) / |Delta <K_A>| >= 0.10 on a pre-declared scan grid (Hamiltonian eps in [1e-4, 20], affine eps in [1e-4, 1])",
                ],
                scope=(
                    "Numerical statement for the tested finite-dimensional toy models, perturbation directions and "
                    "amplitude grids. The failure amplitudes are model-dependent O(0.1) values, not universal "
                    "constants, and no claim about gravity or continuum field theory is made."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-011",
            ),
            "checks": as_checks(checks_c2),
        },
        {
            "claim": make_claim(
                "C-ENT-3",
                "The remainder-relative-entropy identity and the diagonal 2x2 thermal first law hold exactly, and the 2x2/2x3 rational thermal marginals are exact",
                "Symbolically, for a diagonal two-level reference state with eigenvalues (l, 1-l) and perturbed "
                "state with eigenvalues (m, 1-m), the expression Delta S_A - Delta <K_A> + S(rho'||rho) simplifies "
                "exactly to 0, so the remainder equals minus the relative entropy. For the exact diagonal 2x2 "
                "bipartite thermal family H = diag(0,1,2,3), the derivative at beta0 of S_A(beta) minus the "
                "derivative of <K_A(beta0)>_rho(beta) simplifies exactly to 0. At beta = ln 2, the exact rational "
                "partition functions and reduced marginals are Z = 15/8, rho_A = diag(4/5, 1/5) for 2x2 and "
                "Z = 63/32, rho_A = diag(8/9, 1/9) for 2x3.",
                assumptions=[
                    "Diagonal (commuting) states for the symbolic identities; positive eigenvalues so logarithms exist",
                    "Exact diagonal 2x2 bipartite Hamiltonian H = diag(0,1,2,3) with subsystem A the first qubit factor",
                    "Exact rational evaluation at beta = ln 2 for diagonal H = diag(0..d-1) with d = dim A * dim B",
                ],
                scope=(
                    "Exact algebraic statements for the diagonal two-level identity, the diagonal 2x2 thermal "
                    "temperature-derivative family and the rational thermal marginals. They do not prove the "
                    "first law for arbitrary non-diagonal finite-dimensional states, which remains covered only "
                    "numerically by C-ENT-1 and C-ENT-2."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-011",
            ),
            "checks": as_checks(checks_c3),
        },
    ]

    rows = "\n".join(
        f"| {c['name']} | {c['derivative_mismatch']:.2e} | {c['exponent']:.4f} | "
        f"{c['eps_fail'] if c['eps_fail'] is not None else 'none'} | "
        f"{c['rel_dev_at_eps_1']:.3f} | {c['max_identity_error']:.2e} |"
        for c in curves
    )
    symbolic_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in symbolic_exact
    )
    numeric_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in numeric
    )
    theory_md = f"""# T-009 - Entanglement first law in a finite-dimensional toy model

**Result:** For finite-dimensional bipartite toy systems (2x2 and 2x3) in a
canonical thermal state, the entanglement first law Delta S_A = Delta <K_A>
holds to first order in small perturbations (C-ENT-1, **NUMERICALLY_SUPPORTED**).
The remainder equals minus the quantum relative entropy of the perturbed
reduced state with respect to the reference state, is non-positive, scales
quadratically, and the linear relation fails at finite O(0.1) amplitudes
(C-ENT-2, **NUMERICALLY_SUPPORTED**). The remainder identity and the diagonal
2x2 thermal first law are also exact symbolic statements (C-ENT-3,
**FORMALLY_VERIFIED**). This is a toy quantum system result only; there is no
holographic or gravitational claim.

## Setup

- Systems: dim A = 2, dim B in {{2, 3}} (total dimension 4 and 6).
- Reference state: rho_AB = exp(-beta H_AB) / Z with beta = {analysis['beta']} and
  fixed real symmetric Hamiltonians H_AB in `physics/entanglement_first_law.py`.
- Reduced state rho_A = Tr_B rho_AB; S_A = -Tr rho_A ln rho_A;
  K_A = -ln rho_A evaluated in the reference state.
- Perturbations (six curves):
  1. Hamiltonian H_AB + eps V1 and H_AB + eps V2 for both systems;
  2. affine mixing rho(eps) = (1-eps) rho_ref + eps sigma with
     sigma = exp(-beta(H_AB + 1.5 V1))/Z, for eps in [0, 1].
- Exact identity used: Delta S_A - Delta <K_A> = -S(rho_A(eps) || rho_A).

## Numerical results per curve

| Curve | max relative derivative mismatch | remainder exponent | first eps with rel. dev. >= 10% | rel. dev. at eps=1 | max identity error |
| --- | --- | --- | --- | --- | --- |
{rows}

- Maximum relative mismatch of dS/deps and d<K>/deps at eps = 0:
  {max_deriv:.2e}.
- Remainder exponent range over the small-amplitude grid {list(efl.EPS_FIT)}:
  [{exp_min:.4f}, {exp_max:.4f}].
- Maximum identity error |remainder + S(rho_A'||rho_A)|: {max_identity:.2e};
  minimum sampled eigenvalue across all states: {min_eig:.2e}.
- Failure amplitudes under the pre-declared 10% criterion: between
  {min_fail:g} and {max_fail:g} across all six curves. The linear first-law
  relation is therefore a small-perturbation statement: at O(0.1) relative
  perturbation strength the second-order relative entropy becomes comparable
  to the first-order modular energy change.

## Exact and symbolic checks

{symbolic_rows}

## Numeric checks

{numeric_rows}

## Interpretation and limits

- The first law is a Taylor-expansion statement: the remainder is the
  non-negative relative entropy S(rho_A'||rho_A), which is second order in the
  perturbation amplitude. At finite amplitude it grows and the linear relation
  fails; the failure amplitude depends on the system and perturbation and is
  not a universal constant.
- The modular Hamiltonian is fixed at the reference state, as required by the
  first-law expansion. Recomputing K_A from the perturbed state would make
  <K_A> equal to S_A identically and would trivialise the test.
- Only finite-dimensional systems, canonical thermal reference states,
  fixed Hamiltonians and six deterministic perturbation curves were tested.
  No continuum, field-theoretic, holographic or quantum-gravity statement
  follows from this toy model.
- Connection to H-008 (spacetime geometry from entanglement structure): the
  first law is one ingredient sometimes used in entanglement-geometry
  arguments, but this task does not derive geometry or gravity. H-008 remains
  a **HYPOTHESIS**.

## Scope note

Toy quantum system only. No holographic gravity claim. Runtime for this
experiment: {runtime_s:.3f} s.
"""
    return {
        "claims": claims,
        "theory": {"id": "T-009", "title": "Entanglement first law in a finite-dimensional toy model", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-011",
                "title": "Finite-dimensional thermal entanglement first law with quadratic relative-entropy remainder",
                "statement": (
                    "For canonical thermal states of finite-dimensional bipartite toy systems with full-rank "
                    "reduced state, small state perturbations satisfy Delta S_A = Delta <K_A> + O(eps^2) with "
                    "remainder -S(rho_A'||rho_A) <= 0, and the linear relation fails at finite perturbation amplitude."
                ),
                "claim_id": "C-ENT-1",
                "notes": (
                    "Numerically supported for 2x2 and 2x3 toy systems and six perturbation curves; exact symbolic "
                    "remainder identity and diagonal 2x2 thermal derivative identity are FORMALLY_VERIFIED in "
                    "C-ENT-3. No gravity or holography claim; H-008 remains HYPOTHESIS."
                ),
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Test the entanglement first law for non-thermal reference states and subsystem algebras in finite dimensions.",
            "Keep the connection to H-008 (entanglement geometry) as a hypothesis; no gravitational claim without a separate construction.",
        ],
        "metrics": {
            "beta": analysis["beta"],
            "curves": [c["name"] for c in curves],
            "max_derivative_mismatch": max_deriv,
            "exponent_range": [round(exp_min, 4), round(exp_max, 4)],
            "max_identity_error": max_identity,
            "eps_fail_range": [min_fail, max_fail],
            "runtime_seconds": round(runtime_s, 3),
        },
    }
