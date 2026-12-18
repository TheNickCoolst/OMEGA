"""T-003: Schwarzschild black-hole thermodynamics and the Bekenstein bound."""
from __future__ import annotations

from experiments.common import as_checks, make_claim
from physics import black_hole_thermo as bh

TASK_ID = "T-003"


def run(task: dict, ctx: dict) -> dict:
    num_checks = bh.checks_numeric()
    num_data = next((c.data for c in num_checks if c.name == "numeric_solar_mass_positive"), {})

    claims = [
        {
            "claim": make_claim(
                "C-BH-1",
                "Schwarzschild horizon thermodynamics satisfies the first law, the Smarr relation and the area law",
                "For the Schwarzschild metric with r_s = 2GM/c^2, A = 4 pi r_s^2 = 16 pi G^2 M^2/c^4, "
                "T = hbar c^3/(8 pi G M k_B) and S = k_B c^3 A/(4 G hbar) = 4 pi k_B G M^2/(hbar c): "
                "d(M c^2) = T dS, M c^2 = 2 T S, and S = k_B A/(4 l_P^2) with l_P^2 = hbar G/c^3.",
                assumptions=[
                    "Static Schwarzschild geometry in general relativity",
                    "Semiclassical QFT on a fixed background (Hawking temperature)",
                    "Leading Bekenstein-Hawking area entropy; no quantum-gravity corrections",
                ],
                scope="Identities of the leading semiclassical formulas. They do not prove that the entropy is exactly area/4 in full quantum gravity.",
                task_id=TASK_ID,
                hypothesis_id="H-003",
            ),
            "checks": as_checks(bh.checks_thermodynamics()),
        },
        {
            "claim": make_claim(
                "C-BH-2",
                "The Schwarzschild black hole saturates the Bekenstein bound at R = r_s and lies strictly below it for R > r_s",
                "With S = 4 pi k_B G M^2/(hbar c), E = M c^2 and R = r_s = 2GM/c^2, the Bekenstein bound "
                "S <= 2 pi k_B R E/(hbar c) is saturated exactly; at R = 2 r_s the bound equals 2S.",
                assumptions=["Bekenstein entropy bound as stated", "R is an enclosing radius for the system"],
                scope="Exact statement about the leading formulas; the Bekenstein bound itself is a conjecture-level entropy bound, not derived here from quantum gravity.",
                task_id=TASK_ID,
                hypothesis_id="H-003",
            ),
            "checks": as_checks(bh.checks_bekenstein()),
        },
        {
            "claim": make_claim(
                "C-BH-3",
                "A solar-mass Schwarzschild black hole has positive entropy and temperature, with S/k_B about 1.05e77 and T about 6.17e-8 K",
                "Using GM_sun = 1.3271244e20 m^3/s^2 (IAU 2015) and CODATA 2022 constants, M_sun = GM_sun/G, "
                "T = hbar c^3/(8 pi GM_sun k_B), S/k_B = 4 pi k_B GM_sun^2/(hbar c G). Interval arithmetic confirms positivity and G-uncertainty propagation.",
                assumptions=["IAU 2015 nominal solar mass parameter", "CODATA 2022 G, h, c, k_B"],
                scope="Numerical illustration, not an observational result.",
                task_id=TASK_ID,
                hypothesis_id="H-003",
            ),
            "checks": as_checks(num_checks),
        },
    ]

    theory_md = f"""# T-003 - Schwarzschild thermodynamics, Smarr relation and the Bekenstein bound

**Result:** Exact symbolic identities verified for the leading Bekenstein-Hawking
formulas; numerical illustration for a solar-mass black hole.

## Definitions

- Schwarzschild radius: r_s = 2GM/c^2
- Horizon area: A = 4 pi r_s^2 = 16 pi G^2 M^2 / c^4
- Hawking temperature: T = hbar c^3 / (8 pi G M k_B)
- Bekenstein-Hawking entropy: S = k_B c^3 A / (4 G hbar) = 4 pi k_B G M^2 / (hbar c)

## Verified identities

1. First law: d(M c^2)/dM = c^2 = T dS/dM.
2. Smarr relation: M c^2 = 2 T S.
3. Area law: S = k_B A / (4 l_P^2) with l_P^2 = hbar G / c^3.
4. Bekenstein bound: S = 2 pi k_B r_s E / (hbar c) at R = r_s; for R = 2 r_s the
   bound is 2S, so S < bound strictly for R > r_s.
5. Negative heat capacity: dT/dM = -T/M < 0 for M > 0.

## Solar-mass illustration

- M_sun = {num_data.get('M_sun_kg', '')} kg
- r_s = {num_data.get('r_s_m', '')} m
- T_H = {num_data.get('T_H_K', '')} K
- S/k_B = {num_data.get('S_over_kB', '')}
- S = {num_data.get('S_bits', '')} bits

## Verification

Symbolic residuals simplify to zero; exact coefficient checks; 60-digit
mpmath evaluation; interval arithmetic with the G uncertainty; Critic checks
for domain, sign and scope.

## Limitations

- Leading semiclassical order only; no greybody factors, species problem or
  quantum-gravity corrections.
- The Bekenstein bound is saturated by Schwarzschild only because R is chosen
  as r_s. It is not a generic equality.
- The first law for the leading formulas does not by itself explain the
  microstates or resolve the information paradox.

## Next question

Does the same horizon thermodynamics imply the Einstein equations?
See T-007 (proposed).
"""

    return {
        "claims": claims,
        "theory": {"id": "T-003", "title": "Schwarzschild thermodynamics and the Bekenstein bound", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-003",
                "title": "Leading Schwarzschild thermodynamics satisfies the first law, Smarr relation and Bekenstein saturation",
                "statement": "The Bekenstein-Hawking entropy and Hawking temperature of Schwarzschild satisfy dE = T dS, E = 2TS and saturate the Bekenstein bound at R = r_s.",
                "claim_id": "C-BH-1",
                "notes": "Formal identities of the leading semiclassical formulas; not a full quantum-gravity derivation.",
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Derive the Einstein equations from horizon thermodynamics (Jacobson 1995) as T-007.",
            "Study corrections to the area law and the information paradox as T-012.",
        ],
        "metrics": num_data,
    }
