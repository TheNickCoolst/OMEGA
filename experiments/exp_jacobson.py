"""T-007: thermodynamic derivation of the Einstein coupling (Jacobson route)."""
from __future__ import annotations

from experiments.common import as_checks, make_claim
from physics import jacobson_thermo as jt

TASK_ID = "T-007"


def run(task: dict, ctx: dict) -> dict:
    checks = jt.checks_algebra() + jt.checks_scope()
    claims = [
        {
            "claim": make_claim(
                "C-JAC-1",
                "Horizon thermodynamics fixes the Einstein coupling 8 pi G / c^4 under stated equilibrium assumptions",
                (
                    "Under the stated local Rindler equilibrium assumptions (theta = sigma = 0 at p, entropy density "
                    "eta = k_B c^3/(4 G hbar), Unruh temperature T = hbar a/(2 pi c k_B)), delta Q = T dS for all null "
                    "horizon generators gives R_ab k^a k^b = (8 pi G / c^4) T_ab k^a k^b. Because g_ab k^a k^b = 0, the "
                    "trace and cosmological-constant terms drop out of this projection; Lambda enters only as an "
                    "undetermined integration constant."
                ),
                assumptions=[
                    "Local Rindler causal horizon through each spacetime point, with boost Killing vector chi^a = -kappa lambda k^a",
                    "Local thermodynamic equilibrium at p: expansion theta = 0 and shear sigma_ab = 0; O(lambda^2) terms neglected",
                    "Horizon entropy proportional to area with Bekenstein-Hawking density eta = k_B c^3/(4 G hbar)",
                    "Unruh temperature T_U = hbar a/(2 pi c k_B) for an accelerated observer just inside the horizon",
                    "Matter stress tensor T_ab with negligible quantum fluctuations; lambda and kappa cancel from the coefficient",
                ],
                scope=(
                    "Algebraic coefficient matching, Raychaudhuri expansion and SI dimensional analysis in a local thermodynamic "
                    "argument. The standard inference from the null-null projection to the full Einstein equations uses the "
                    "Bianchi identity and stress-energy conservation and is stated, not formalised. The claim that nature "
                    "realises the equilibrium conditions is the HYPOTHESIS H-009, not part of this verified claim."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-009",
            ),
            "checks": as_checks(checks),
        }
    ]

    theory_md = """# T-007 - The Einstein equation as an equation of state

**Result:** Claim C-JAC-1 is **FORMALLY_VERIFIED** as an algebraic and
dimensional calculation under explicit local-equilibrium assumptions. The
physical statement that nature realises these conditions remains
**HYPOTHESIS** (H-009).

## Route

The calculation follows the local Rindler-horizon argument of Jacobson
(Phys. Rev. Lett. 75, 1260 (1995), DOI 10.1103/PhysRevLett.75.1260) and checks
every algebraic step symbolically in this repository.

In natural units G = c = hbar = k_B = 1:

1. Bekenstein-Hawking area law: S = A/4, so the entropy density is
   eta = dS/dA = 1/4.
2. Unruh temperature: T_U = kappa/(2 pi), where kappa is the acceleration of
   the Rindler observer (a -> kappa in natural units).
3. Boost Killing vector near p: chi^a = -kappa lambda k^a; horizon volume
   element dSigma^b = k^b dlambda dA. Heat flux:
   delta Q = -kappa integral lambda T_ab k^a k^b dlambda dA.
4. Raychaudhuri equation with theta = sigma = 0 at p:
   theta = -lambda R_ab k^a k^b + O(lambda^3), hence
   delta A = -integral lambda R_ab k^a k^b dlambda dA and
   delta S = -eta integral lambda R_ab k^a k^b dlambda dA.
5. delta Q = T_U delta S for every null generator gives
   R_ab k^a k^b = (2 pi / eta) T_ab k^a k^b = 8 pi T_ab k^a k^b.
6. The coefficient is independent of lambda and kappa. With SI dimensions,
   [(G/c^4) T_ab] = L^-2 = [R_ab], so the coupling is 8 pi G / c^4.

The trace term -1/2 R g_ab and a cosmological term Lambda g_ab vanish on
null vectors. Promoting the null-null equality to the full Einstein equation
uses the standard algebraic lemma (a symmetric tensor vanishing on all null
vectors is proportional to g_ab) together with the contracted Bianchi identity
and stress-energy conservation; Lambda appears as an integration constant.

## What is not proved

- That spacetime is everywhere in local thermodynamic equilibrium on Rindler
  horizons.
- That horizon entropy is exactly the Bekenstein-Hawking area term in quantum
  gravity.
- Non-equilibrium entropy production terms, bulk viscosity, higher-curvature
  corrections, or the origin of Lambda.
- Any quantum-gravity derivation of the Einstein equation.

H-009 therefore stays **HYPOTHESIS**. What the cycle establishes is precise:
*if* the local equilibrium thermodynamic assumptions hold, the coefficient
8 pi G/c^4 is fixed by the area law and the Unruh temperature with no free
parameter besides Lambda.
"""

    return {
        "claims": claims,
        "theory": {"id": "T-007", "title": "Thermodynamic derivation of the Einstein coupling (Jacobson route)", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-009",
                "title": "The Einstein equations follow from horizon thermodynamics",
                "statement": (
                    "At every spacetime point, local Rindler horizons satisfy delta Q = T dS with Unruh temperature "
                    "and Bekenstein-Hawking entropy density accurately enough that the Einstein equations hold as an "
                    "equation of state, up to a cosmological constant."
                ),
                "claim_id": None,
                "notes": (
                    "Algebraic coefficient matching is FORMALLY_VERIFIED in C-JAC-1 under explicit equilibrium assumptions. "
                    "The physical claim that nature realises these conditions remains HYPOTHESIS; non-equilibrium terms and "
                    "quantum-gravity corrections are not addressed."
                ),
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Implement T-008: spectral dimension of 2D causal sets.",
            "Test non-equilibrium entropy production terms beyond local equilibrium (new follow-up task; no claim yet).",
            "Check whether the trace term integration constant can be fixed by additional thermodynamic input (open hypothesis).",
        ],
        "metrics": {"einstein_coupling_natural_units": "8*pi", "entropy_density_natural_units": "1/4"},
    }
