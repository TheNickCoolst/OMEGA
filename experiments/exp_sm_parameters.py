"""T-011: Dimensionless parameters of the Standard Model: inventory and structure.

Builds a sourced inventory from CODATA 2022 and PDG 2026 data, proves the exact
dimensional no-go for monomials in G, hbar and c, checks internal consistency
of the inventory, and records candidate deeper origins only as HYPOTHESIS.
"""
from __future__ import annotations

import time
from pathlib import Path

from experiments.common import as_checks, make_claim
from physics import sm_parameters as sm

TASK_ID = "T-011"


def _fmt_value(p: dict) -> str:
    if p.get("value") is None:
        return f"|{p['symbol']}| <~ {p['upper_bound']:.0e}"
    if p.get("uncertainty") is not None:
        return f"{p['value']:.6g} +- {p['uncertainty']:.2g}"
    return f"{p['value']:.6g} +{p['uncertainty_plus']:.2g}/-{p['uncertainty_minus']:.2g}"


def _inventory_rows(doc: dict) -> str:
    rows = []
    for p in doc["parameters"]:
        rows.append(
            f"| `{p['id']}` | {p['class']} | {_fmt_value(p)} | {p['scheme']}; {p['scale']} | "
            f"{p['source_id']}: {p['source_locator']} |"
        )
    for d in doc["derived"]:
        rows.append(
            f"| `{d['id']}` | {d['class']} | {d['value']:.6e} +- {d['uncertainty']:.2e} | derived: `{d['definition']}` | "
            f"{', '.join(d['source_ids'])}: {d['source_locator']} |"
        )
    return "\n".join(rows)


def _source_rows(doc: dict) -> str:
    return "\n".join(
        f"| `{s['id']}` | {s['citation']} | {s['locator']} | {s['url']} | {s['retrieved_at']} |"
        for s in doc["sources"]
    )


def run(task: dict, ctx: dict) -> dict:
    start = time.perf_counter()
    root = Path(ctx.get("root", sm.ROOT)) if isinstance(ctx, dict) else sm.ROOT
    dataset_path = root / "datasets" / "sm_parameters.json"
    doc = sm.load_parameters(dataset_path)
    symbolic_exact, numeric, extra = sm.run_checks(doc)
    analysis = extra["metrics"]
    critic = extra["critic"]
    by_name = {c.name: c for c in symbolic_exact + numeric + critic}
    runtime_s = time.perf_counter() - start

    iv = analysis["intervals"]
    closest = iv["closest_to_one"]
    mx = analysis["mixing"]
    inv = analysis["inverse_relations"]
    cosmo = analysis["cosmological"]
    counts = {
        "parameters": analysis["parameter_count"],
        "derived": analysis["derived_count"],
        "sources": analysis["source_count"],
        "measured": iv["measured_direct_count"],
        "bounds": iv["bound_count"],
    }

    checks_c1 = [
        by_name["exact_dimension_matrix_det"],
        by_name["symbolic_dimension_matrix_residual"],
        by_name["interval_all_direct_entries_exclude_one"],
        by_name["critic_monomial_scope"],
        by_name["critic_source_verification_audit"],
        by_name["critic_inventory_not_first_principles"],
    ]
    checks_c2 = [
        by_name["numeric_inventory_counts"],
        by_name["numeric_source_metadata_complete"],
        by_name["numeric_ckm_pmns_unitarity"],
        by_name["numeric_inverse_relations"],
        by_name["numeric_derived_cosmological_ratios"],
        by_name["numeric_theta_qcd_bound_recorded"],
        by_name["critic_source_verification_audit"],
        by_name["critic_scheme_scale_and_model_scope"],
        by_name["critic_inventory_not_first_principles"],
    ]

    claims = [
        {
            "claim": make_claim(
                "C-SM-1",
                "Listed Standard Model and cosmological dimensionless parameters cannot be fixed by G, hbar and c dimensional analysis",
                "The dimension matrix of (G, hbar, c) in (M,L,T) row order has determinant 2 and trivial null space, "
                "so the only dimensionless monomial G^a hbar^b c^d is 1. For all "
                f"{counts['measured']} measured direct entries in datasets/sm_parameters.json the published "
                "uncertainty interval excludes 1, and the QCD vacuum angle obeys the published bound "
                "|theta_QCD| <~ 1e-10 < 1. The closest measured interval to 1 is "
                f"{closest['id']} at a conservative {closest['sigma_distance_to_one']:.2f} sigma from 1 "
                f"(interval [{closest['low']:.6g}, {closest['high']:.6g}] {closest['unit']}). Hence none of the "
                "listed dimensionless parameters follows from G, hbar, c dimensional analysis alone; the T-002 "
                "no-go (H-002 REFUTED) remains in force for this extended inventory.",
                assumptions=[
                    "Classical dimensional analysis with independent base dimensions M, L, T",
                    "Only G, hbar and c are admitted to construct dimensionless monomials; rational exponents",
                    "Published CODATA 2022 and PDG 2026 central values and standard uncertainties as stored in datasets/sm_parameters.json",
                    "theta_QCD is treated as an order-of-magnitude upper bound |theta| <~ 1e-10 from EDM limits, not as a measured central value",
                ],
                scope=(
                    "Exact no-go for dimensionless monomials in G, hbar, c, combined with sourced intervals showing "
                    "that the listed parameters are not 1. The empirical intervals are published inputs, not derived "
                    "here. The result does not exclude deeper theories with new fields, charges, moduli, fixed points "
                    "or landscape/anthropic selection, and it does not derive any parameter value."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-002",
            ),
            "checks": as_checks(checks_c1),
        },
        {
            "claim": make_claim(
                "C-SM-2",
                "Sourced dimensionless-parameter inventory is traceable and internally consistent",
                f"The inventory records {counts['parameters']} direct entries (15 measured values and 1 bound), "
                f"{counts['derived']} derived entries and {counts['sources']} official NIST/PDG sources with "
                "retrieval date 2026-12-20, exact table/section locators and allowed dimensionless units. "
                "Its central CKM and PMNS parameter sets form unitary 3x3 mixing matrices with maximum unitarity "
                f"residual {mx['max_mixing_unitarity_error']:.2e}. The published inverse pairs agree: "
                f"|alpha * alpha^-1 - 1| = {inv['alpha_inverse_consistency_error']:.2e} and the relative "
                f"deviation of (m_e/m_p)^-1 from m_p/m_e is {inv['mass_ratio_inverse_relative_error']:.2e}. "
                f"Recomputation from the stored PDG/CODATA inputs gives Lambda l_P^2 = {cosmo['computed_lambda_lp2']} "
                f"and rho_Lambda/rho_Pl = {cosmo['computed_rho_ratio']}, matching the stored values to "
                f"{max(cosmo['lambda_lp2_relative_error'], cosmo['rho_ratio_relative_error']):.2e} relative. "
                "This is provenance and arithmetic consistency only; no parameter is derived from first principles.",
                assumptions=[
                    "Published values are taken from CODATA 2022 and PDG 2026 (Table 1.1; CKM Eqs. 12.26-12.28; Neutrino Table 14.7 column Ref. [193] w SK-ATM & IC24, NO; QCD Sec. 9.1; Astrophysical Table 2.1)",
                    "CKM and PMNS central values are interpreted in the standard 3x3 unitary parameterization with three angles and one Dirac phase",
                    "PMNS values assume three-neutrino mixing with normal ordering; theta_QCD is a bound, not a central value",
                    "Derived cosmological ratios use rounded PDG Lambda and G, h, c with first-order uncertainty propagation; h and c are exact",
                ],
                scope=(
                    "Data provenance, source metadata and arithmetic consistency of the published inventory only. "
                    "The check does not re-measure any quantity and does not derive any parameter or origin. "
                    "Scheme/scale dependence, model dependence and omitted sectors (Yukawa couplings, Higgs quartic, "
                    "absolute neutrino masses, Majorana phases) are stated explicitly."
                ),
                task_id=TASK_ID,
                hypothesis_id="H-002",
            ),
            "checks": as_checks(checks_c2),
        },
    ]

    check_rows = "\n".join(
        f"- `{c.name}` ({c.kind}): {'pass' if c.passed else 'FAIL'} - {c.detail}"
        for c in symbolic_exact + numeric + critic
    )
    inventory_rows = _inventory_rows(doc)
    source_rows = _source_rows(doc)
    theory_md = f"""# T-011 - Dimensionless parameters of the Standard Model: inventory and structural origin

**Result:** The inventory of {counts['parameters']} direct dimensionless entries
(15 measured values plus the theta_QCD bound) and {counts['derived']} derived
cosmological ratios is sourced from {counts['sources']} official CODATA 2022
and PDG 2026 documents with retrieval date 2026-12-20 (C-SM-2,
**NUMERICALLY_SUPPORTED** for provenance and internal consistency). The exact
dimension matrix of (G, hbar, c) has determinant 2 and trivial null space, so
the only dimensionless monomial in G, hbar and c is 1; every listed measured
entry has a published interval excluding 1 and the QCD angle obeys
|theta_QCD| <~ 1e-10 < 1 (C-SM-1, **FORMALLY_VERIFIED**). Therefore none of
these numbers follows from G, hbar, c dimensional analysis alone. H-002 remains
**REFUTED**.

**The inventory is not a derivation from first principles.** It does not
explain any value. Candidate deeper origins are recorded only as hypotheses
**H-013..H-016** with status **HYPOTHESIS**.

## Scope and classes

- Gauge couplings: alpha (Q^2 = 0), alpha_s(M_Z) (MS-bar, n_f = 5),
  sin^2 hat(theta)(M_Z) (MS-bar).
- Mass ratios: m_e/m_p, m_e/m_mu, m_e/m_tau.
- CKM mixing angles and CP phase: sin theta_12, sin theta_13, sin theta_23,
  delta (unit radians).
- PMNS mixing parameters and Dirac phase: sin^2 theta_12, sin^2 theta_23,
  sin^2 theta_13, delta_CP (normal ordering; PDG Table 14.7 column with
  SK-ATM & IC24 data, Ref. [193]).
- CP phase bound: theta_QCD, order-of-magnitude upper bound |theta| <~ 1e-10.
- Cosmological term: Omega_Lambda directly from PDG Table 2.1; derived
  Lambda l_P^2 = Lambda hbar G/c^3 and rho_Lambda/rho_Pl = Lambda l_P^2/(8 pi).

Quark Yukawa couplings at a fixed scheme and scale, the Higgs quartic
coupling, absolute neutrino masses and Majorana phases are not listed as
direct entries; the inventory is an explicit representative set, not a claim
to enumerate every parameter of the Standard Model.

## Sourced inventory

| ID | Class | Published value | Scheme / scale | Source / exact locator |
| --- | --- | --- | --- | --- |
{inventory_rows}

## Sources checked on 2026-12-20

| ID | Citation | Table / section | URL | Retrieved |
| --- | --- | --- | --- | --- |
{source_rows}

## C-SM-1 - Dimensional no-go (FORMALLY_VERIFIED)

The 3x3 dimension matrix of (G, hbar, c) has determinant 2. Its null space is
trivial: G^a hbar^b c^d is dimensionless iff a = b = d = 0, so the only
dimensionless monomial is 1. All 15 measured direct entries have uncertainty
intervals that exclude 1; the closest is {closest['id']} at a conservative
{closest['sigma_distance_to_one']:.2f} sigma (interval
[{closest['low']:.6g}, {closest['high']:.6g}] {closest['unit']}). The QCD angle is
bounded by 1e-10 < 1. This extends the T-002 result from alpha to the listed
inventory; H-002 (deriving alpha as a monomial in G, hbar, c) stays REFUTED.

The no-go is limited to monomial dimensional analysis. It does not forbid a
deeper theory with additional dimensionless structure and does not derive any
number.

## C-SM-2 - Provenance and internal consistency (NUMERICALLY_SUPPORTED)

- Maximum CKM/PMNS unitarity residual: {mx['max_mixing_unitarity_error']:.2e};
  |det V_CKM| = {mx['ckm_abs_det']:.12f}; |det U_PMNS| = {mx['pmns_abs_det']:.12f}.
- |alpha * alpha^-1 - 1| = {inv['alpha_inverse_consistency_error']:.2e};
  relative deviation of (m_e/m_p)^-1 from m_p/m_e = {inv['mass_ratio_inverse_relative_error']:.2e}.
- Lambda l_P^2 = {cosmo['computed_lambda_lp2']} +- {cosmo['computed_lambda_lp2_uncertainty']}
  (relative error of stored value {cosmo['lambda_lp2_relative_error']:.2e}); the
  factor 8 pi between Lambda l_P^2 and rho_Lambda/rho_Pl agrees to
  {cosmo['eight_pi_factor_relative_error']:.2e}.
- Source metadata: {counts['sources']} NIST/PDG sources, all entries carry URL,
  retrieval date and exact locator; theta_QCD has no invented central value.

## Candidate structural origins (all HYPOTHESIS, not derived)

| Class | Candidate deeper origin (speculative) | Hypothesis |
| --- | --- | --- |
| Gauge couplings | UV fixed point, unification boundary condition, compactification moduli or discrete symmetry | H-013 |
| Mass ratios and CKM/PMNS parameters | Compactification moduli, flavor symmetries, landscape statistics or vacuum selection (possibly with anthropic selection) | H-014 |
| theta_QCD | Peccei-Quinn symmetry (axion) or another UV/CP-conserving boundary condition | H-015 |
| Cosmological term | Landscape statistics with anthropic selection or dynamical relaxation/sequestering | H-016 |

These are candidate structural origins only. No working model is constructed,
no parameter is fitted, and none of these statements is evidence for a
specific deeper theory. H-013..H-016 remain **HYPOTHESIS** with no claim link.

## Check results

{check_rows}

## Scope and critic audit

- No fabricated values: every number traces to a checked NIST CODATA 2022 page
  or PDF or a PDG 2026 review table/equation, with retrieval date 2026-12-20.
- Scheme and scale matter: alpha_s(M_Z) and sin^2 hat(theta)(M_Z) are MS-bar
  values at M_Z; PMNS values assume normal ordering; theta_QCD is a bound;
  Omega_Lambda and Lambda depend on the flat LambdaCDM fit to Planck 2018 data.
- The derived Planck-unit ratios are computed from rounded PDG values and
  CODATA constants; they are not measurements with independent precision.
- A passed consistency check is not a physical theory and not a derivation of
  any constant. Runtime for this experiment: {runtime_s:.3f} s.
"""
    return {
        "claims": claims,
        "theory": {
            "id": "T-011",
            "title": "Dimensionless parameters of the Standard Model: inventory and structural origin",
            "markdown": theory_md,
        },
        "hypotheses": [
            {
                "id": "H-013",
                "title": "Gauge couplings may be fixed by UV fixed points, unification or moduli",
                "statement": (
                    "The measured gauge couplings alpha, alpha_s(M_Z) and sin^2 hat(theta)(M_Z) are low-energy "
                    "images of fixed points of a renormalization-group flow, unification boundary conditions, "
                    "compactification moduli or discrete symmetries in a deeper theory."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-011 as a candidate deeper origin. No flow, unification group, modulus or "
                    "symmetry is constructed and no value is derived; remains HYPOTHESIS."
                ),
            },
            {
                "id": "H-014",
                "title": "Flavor parameters may arise from compactification moduli, flavor symmetries or landscape selection",
                "statement": (
                    "The charged-fermion mass ratios and the CKM and PMNS mixing angles and CP phases are functions "
                    "of compactification moduli, discrete flavor symmetries, or vacuum statistics and selection in "
                    "a landscape."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-011 as a candidate deeper origin covering mass ratios and quark/lepton mixing. "
                    "No fit or derivation is performed; remains HYPOTHESIS."
                ),
            },
            {
                "id": "H-015",
                "title": "The bound on theta_QCD is explained by a symmetry or UV boundary condition",
                "statement": (
                    "The small QCD vacuum angle |theta_QCD| <~ 1e-10 follows from a symmetry such as Peccei-Quinn "
                    "or from a CP-conserving UV boundary condition in a deeper theory."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-011 as a candidate origin for the strong CP bound. No axion model or UV "
                    "construction is tested; remains HYPOTHESIS."
                ),
            },
            {
                "id": "H-016",
                "title": "The cosmological-term ratios are explained by landscape selection or dynamical relaxation",
                "statement": (
                    "The small dimensionless cosmological ratios Omega_Lambda ~ 0.685 (measured density fraction) "
                    "and Lambda l_P^2 ~ 2.84e-122 (derived from rounded PDG inputs) follow from landscape statistics "
                    "with anthropic selection, or from a dynamical relaxation/sequestering mechanism."
                ),
                "claim_id": None,
                "notes": (
                    "Proposed by T-011 as a candidate origin for the cosmological term. No measure, prior or "
                    "dynamical model is constructed; remains HYPOTHESIS."
                ),
            },
        ],
        "failed_approaches": [],
        "next_ideas": [
            "Construct and test a concrete renormalization-group fixed-point or unification model for gauge couplings as a separate task.",
            "Test a concrete flavor-symmetry or moduli model against CKM/PMNS data with explicit assumptions.",
            "Compare landscape/anthropic measures for the cosmological constant with explicit priors; no derivation claim.",
            "Extend the dimensionless inventory to scale-dependent Yukawa couplings, the Higgs quartic coupling and neutrino mass parameters with scheme/scale metadata.",
        ],
        "metrics": {
            "parameter_count": counts["parameters"],
            "derived_count": counts["derived"],
            "source_count": counts["sources"],
            "class_counts": analysis["class_counts"],
            "measured_direct_count": counts["measured"],
            "bound_count": counts["bounds"],
            "closest_to_one_id": closest["id"],
            "closest_sigma_distance": closest["sigma_distance_to_one"],
            "max_mixing_unitarity_error": mx["max_mixing_unitarity_error"],
            "alpha_inverse_consistency_error": inv["alpha_inverse_consistency_error"],
            "mass_ratio_inverse_relative_error": inv["mass_ratio_inverse_relative_error"],
            "lambda_lp2": cosmo["computed_lambda_lp2"],
            "rho_lambda_over_rho_planck": cosmo["computed_rho_ratio"],
            "runtime_seconds": round(runtime_s, 3),
        },
    }
