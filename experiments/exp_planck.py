"""T-001: Planck units from G, hbar, c."""
from __future__ import annotations

from experiments.common import as_checks, make_claim
from physics import planck_units as pu

TASK_ID = "T-001"


def run(task: dict, ctx: dict) -> dict:
    dim_data = pu.dimensional_analysis()
    val_data = pu.numeric_values()

    claims = [
        {
            "claim": make_claim(
                "C-PLANCK-1",
                "Planck scales are the unique products of G, hbar, c with length, time, mass and energy dimensions",
                "Let [G] = M^-1 L^3 T^-2, [hbar] = M L^2 T^-1, [c] = L T^-1. The dimension matrix is invertible "
                "(det = 2 in (M,L,T) row order). Hence for each target dimension M^p L^q T^r there is a unique triple of rational "
                "exponents (a,b,d) with [G^a hbar^b c^d] = M^p L^q T^r. For length, time, mass and energy: "
                "l_P = G^(1/2) hbar^(1/2) c^(-3/2), t_P = G^(1/2) hbar^(1/2) c^(-5/2), "
                "m_P = G^(-1/2) hbar^(1/2) c^(1/2), E_P = G^(-1/2) hbar^(1/2) c^(5/2). "
                "The null space is trivial: no non-constant product of G, hbar, c is dimensionless.",
                assumptions=["G > 0, hbar > 0, c > 0", "Classical dimensional analysis with independent M, L, T base dimensions"],
                scope="Exact dimensional algebra. Does not derive the numerical values of G, hbar, c and does not assert that the Planck scale is directly observable.",
                task_id=TASK_ID,
                hypothesis_id="H-001",
            ),
            "checks": as_checks(pu.checks_dimensional_uniqueness()),
        },
        {
            "claim": make_claim(
                "C-PLANCK-2",
                "Planck units obey E_P = m_P c^2 = hbar/t_P = k_B T_P, t_P = l_P/c and m_P = hbar/(l_P c)",
                "From the exponent definitions, the algebraic identities t_P = l_P/c, m_P = hbar/(l_P c), "
                "E_P = m_P c^2 = hbar/t_P = k_B T_P hold exactly for positive constants.",
                assumptions=["G > 0, hbar > 0, c > 0, k_B > 0"],
                scope="Algebraic identities among definitions; verified symbolically and at 60-digit precision.",
                task_id=TASK_ID,
                hypothesis_id="H-001",
            ),
            "checks": as_checks(pu.checks_relations()),
        },
        {
            "claim": make_claim(
                "C-PLANCK-3",
                "Planck unit values computed from CODATA 2022 constants agree with published CODATA values within rounding and propagate the uncertainty of G",
                "Using c, h (exact), G = 6.67430(15)e-11 and k_B (exact) from CODATA 2022, the computed values agree "
                "with the published CODATA Planck length, time, mass and temperature to better than 1e-6 relative. "
                "Interval arithmetic with the uncertainty of G encloses the published values and yields relative "
                "half-widths of 1.1e-5 for l_P, t_P, m_P and T_P.",
                assumptions=["CODATA 2022 recommended values", "G uncertainty treated as an interval; h, c, k_B exact in the 2019 SI"],
                scope="Numerical consistency check, not an independent measurement.",
                task_id=TASK_ID,
                hypothesis_id="H-001",
            ),
            "checks": as_checks(pu.checks_numeric_values()),
        },
    ]

    theory_md = f"""# T-001 - Dimensional skeleton: Planck units from G, hbar, c

**Status of core result:** see claims C-PLANCK-1 (formal dimensional theorem) and
C-PLANCK-3 (numerical consistency with CODATA 2022).

## Question

Which scales of length, time, mass and energy can be built from Newton's
constant G, the reduced Planck constant hbar and the speed of light c, and are
they unique?

## Method

Represent every dimension as an exact rational vector in the base (M, L, T).
The columns for G, hbar, c form the matrix

```
        G    hbar   c
L       3     2     1
M      -1     1     0
T      -2    -1    -1
```

Its determinant is 2 (or -2 with rows in L,M,T order), so the matrix is
invertible over the rationals. Solving
the three linear systems for the targets length, time, mass and energy gives
the unique exponents shown in C-PLANCK-1. The trivial null space proves that no
non-constant dimensionless monomial in G, hbar, c exists.

## Results

| Quantity | Formula | Computed (SI) | CODATA 2022 | Relative deviation |
| --- | --- | --- | --- | --- |
| Planck length | sqrt(hbar G / c^3) | {val_data['values']['l_P']} m | {val_data['codata_comparison']['l_P']['codata']} m | {val_data['codata_comparison']['l_P']['relative_deviation']:.2e} |
| Planck time | sqrt(hbar G / c^5) | {val_data['values']['t_P']} s | {val_data['codata_comparison']['t_P']['codata']} s | {val_data['codata_comparison']['t_P']['relative_deviation']:.2e} |
| Planck mass | sqrt(hbar c / G) | {val_data['values']['m_P']} kg | {val_data['codata_comparison']['m_P']['codata']} kg | {val_data['codata_comparison']['m_P']['relative_deviation']:.2e} |
| Planck energy | sqrt(hbar c^5 / G) | {val_data['values']['E_P']} J | - | internal identity checked |
| Planck temperature | sqrt(hbar c^5 / G)/k_B | {val_data['values']['T_P']} K | {val_data['codata_comparison']['T_P']['codata']} K | {val_data['codata_comparison']['T_P']['relative_deviation']:.2e} |

Determinant of dimension matrix: {dim_data['determinant']}. Dimensionless
combinations of G, hbar, c: {len(dim_data['nullspace_dimensionless_combinations'])}.

## Verification

- Exact rational linear algebra (SymPy `linsolve`, rank and null space).
- Z3 proves existence and uniqueness over integers for doubled exponents.
- Lean 4 proofs in `proofs/lean/Omega.lean` (checked by `formal-proofs.yml`).
- Symbolic identities among Planck definitions simplify to zero.
- 60-digit mpmath evaluation gives internal relation residuals below 1e-50.
- Interval arithmetic propagates the CODATA G uncertainty and encloses the
  published central values.

## Limitations

The dimensional skeleton fixes the *form* of the Planck scales, not the
numerical values of G, hbar and c. It does not determine any dimensionless
constant (see T-002). Identifying the Planck scale with the onset of quantum
gravity is a physical hypothesis, not a theorem of dimensional analysis.
"""

    return {
        "claims": claims,
        "theory": {"id": "T-001", "title": "Dimensional skeleton: Planck units from G, hbar, c", "markdown": theory_md},
        "hypotheses": [
            {
                "id": "H-001",
                "title": "Planck scales are the unique dimensionful scales built from G, hbar, c",
                "statement": "Every length, time, mass and energy scale that is monomial in G, hbar and c is unique; the Planck units are those scales.",
                "claim_id": "C-PLANCK-1",
                "notes": "Formal dimensional theorem. Does not fix dimensionless constants or numerical values of G, hbar, c.",
            }
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Test whether any dimensionless constant can be formed from G, hbar, c alone (T-002).",
            "Study the thermodynamic route from horizon entropy to the Einstein equations (T-007, proposed).",
        ],
        "metrics": {"determinant": dim_data["determinant"], "values": val_data["values"]},
    }
