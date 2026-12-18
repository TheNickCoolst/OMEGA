"""T-006: Global Noether current and local U(1) gauge invariance."""
from __future__ import annotations

from experiments.common import as_checks, make_claim
from physics import gauge_noether as gn

TASK_ID = "T-006"


def run(task: dict, ctx: dict) -> dict:
    claims = [
        {
            "claim": make_claim(
                "C-GAUGE-1",
                "The free complex scalar field has a conserved U(1) Noether current on-shell",
                "In 1+1 dimensions, L = (1/2)[(d_t phi1)^2 + (d_t phi2)^2 - (d_x phi1)^2 - (d_x phi2)^2] - (m^2/2)(phi1^2+phi2^2) "
                "is invariant under constant phase rotations (phi1, phi2) -> (phi1 cos a - phi2 sin a, phi1 sin a + phi2 cos a). "
                "The Noether current j^t = phi1 d_t phi2 - phi2 d_t phi1, j^x = phi2 d_x phi1 - phi1 d_x phi2 satisfies "
                "d_t j^t + d_x j^x = phi1 EOM2 - phi2 EOM1, which vanishes on-shell.",
                assumptions=["Classical field theory in 1+1 Minkowski dimensions", "Real scalar doublet representation of U(1)", "Smooth fields, m > 0"],
                scope="Standard Noether theorem verified symbolically for the free complex scalar. Does not derive the existence of gauge fields.",
                task_id=TASK_ID,
                hypothesis_id="H-007",
            ),
            "checks": as_checks(gn.checks_global_noether()),
        },
        {
            "claim": make_claim(
                "C-GAUGE-2",
                "Local U(1) phase invariance requires a gauge connection; the minimal gauged scalar Lagrangian is locally invariant",
                "Under a spacetime-dependent phase rotation with infinitesimal angle alpha(t,x), the ungauged kinetic term "
                "changes by terms proportional to d_t alpha and d_x alpha and is not invariant. Introducing A_mu with "
                "D_mu = d_mu + i q A_mu and the transformation A_mu -> A_mu - d_mu alpha makes the gauged Lagrangian "
                "L = (1/2) sum_a (D_t phi_a)^2 - (1/2) sum_a (D_x phi_a)^2 - (m^2/2) sum_a phi_a^2 - (1/4) F_tx^2 "
                "invariant to first order in alpha for arbitrary alpha(t,x).",
                assumptions=["1+1D real scalar doublet with U(1) charge q", "Infinitesimal gauge transformation", "A_mu is a connection, not a physical polarization"],
                scope="Minimal-coupling argument in a toy Abelian model. It shows how local phase invariance requires a connection; it does not explain the Standard Model gauge group, charge quantisation or coupling values.",
                task_id=TASK_ID,
                hypothesis_id="H-007",
            ),
            "checks": as_checks(gn.checks_local_gauge()),
        },
    ]

    theory_md = """# T-006 - From global phase symmetry to a gauge connection

**Result:** Exact symbolic verification of Noether's theorem for a complex
scalar doublet and of the minimal-coupling mechanism in 1+1 dimensions.

## Global symmetry

For constant phase rotations, the free Lagrangian is invariant. The Noether
current is

- j^t = phi1 d_t phi2 - phi2 d_t phi1
- j^x = phi2 d_x phi1 - phi1 d_x phi2

and its divergence equals phi1 EOM2 - phi2 EOM1, so it vanishes on-shell. An
exact rotating plane-wave solution has constant j^t and j^x.

## Local symmetry

If the phase depends on spacetime, the ungauged kinetic term changes by terms
proportional to derivatives of alpha. Adding a gauge field with
D_mu = d_mu + i q A_mu and A_mu -> A_mu - d_mu alpha cancels all variation
terms to first order.

## Interpretation and limits

This is the standard mechanism by which a local symmetry necessitates a
connection. It is a mathematical result, not a derivation of the gauge group of
the Standard Model. Why nature uses U(1) x SU(2) x SU(3), why charges are
quantised, and why couplings take their values remain open questions.
"""

    return {
        "claims": claims,
        "theory": {"id": "T-006", "title": "Global and local U(1) symmetry", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-007",
                "title": "Local U(1) phase invariance requires a gauge connection",
                "statement": "A locally phase-invariant scalar theory cannot use the ungauged kinetic term; minimal coupling to A_mu restores invariance.",
                "claim_id": "C-GAUGE-2",
                "notes": "Formal toy-model result (1+1D Abelian). Not a derivation of the Standard Model gauge group.",
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Generalise to non-Abelian Yang-Mills and verify the F_ab F^ab invariance symbolically.",
            "Couple the gauge field to gravity and study the origin of gauge/gravity duality (long-term).",
        ],
        "metrics": {"spacetime_dimensions": "1+1", "gauge_group": "U(1)"},
    }
