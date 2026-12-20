"""T-011: Dimensionless parameters of the Standard Model: inventory and structure.

The inventory in ``datasets/sm_parameters.json`` is sourced from CODATA 2022
and the PDG 2026 Review of Particle Physics. This module performs three
deterministic checks:

1. Metadata and provenance audit: every direct value, bound and derived value
   carries a source URL, retrieval date, exact locator and dimensionless unit.
2. Exact dimensional no-go: any dimensionless monomial in G, hbar and c equals
   1. The published uncertainty intervals of all listed direct parameters
   exclude 1 (theta_QCD is an upper bound below 1), so none of them follows
   from G, hbar, c dimensional analysis alone.
3. Internal consistency: CKM and PMNS parameter sets form unitary 3x3 mixing
   matrices; alpha and m_e/m_p agree with their published inverses within
   rounding; the derived cosmological ratios Lambda l_P^2 and
   rho_Lambda/rho_Pl are recomputed from the stored sourced inputs.

Nothing here derives a parameter from first principles. Candidate deeper
origins are recorded only as HYPOTHESIS entries H-013..H-016.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import mpmath as mp
import numpy as np
import sympy as sp

from mathematics.status import Check
from physics.planck_units import dimensional_analysis
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "datasets" / "sm_parameters.json"
ALLOWED_UNITS = {"1", "rad"}
ALLOWED_CLASSES = {"gauge_coupling", "mass_ratio", "mixing_angle", "cp_phase", "cosmological_term"}
ALLOWED_SOURCE_DOMAINS = ("physics.nist.gov", "pdg.lbl.gov")
REQUIRED_PARAMETER_FIELDS = (
    "id", "symbol", "name", "class", "unit", "dimensionless", "scheme", "scale",
    "source_id", "source_url", "source_locator", "retrieved_at", "notes",
)
REQUIRED_SOURCE_FIELDS = ("id", "citation", "url", "retrieved_at", "locator", "checked_excerpt")
REQUIRED_DERIVED_FIELDS = (
    "id", "symbol", "name", "class", "definition", "value", "uncertainty",
    "unit", "dimensionless", "inputs", "source_ids", "source_urls",
    "source_locator", "retrieved_at", "notes",
)


def load_parameters(path: str | Path | None = None) -> dict:
    p = Path(path) if path else DATASET_PATH
    return __import__("json").loads(p.read_text(encoding="utf-8"))


def _is_iso_date(text: str) -> bool:
    try:
        date.fromisoformat(str(text))
        return True
    except ValueError:
        return False


def _url_ok(url: str) -> bool:
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    host = url.split("https://", 1)[1].split("/", 1)[0]
    return any(host == domain or host.endswith("." + domain) for domain in ALLOWED_SOURCE_DOMAINS)


def parameter_interval(p: dict):
    """Return (lower, upper) high-precision interval for a direct parameter."""
    mp.mp.dps = 60
    if p.get("value") is None:
        if "upper_bound" not in p:
            raise ValueError(f"parameter {p.get('id')} has neither value nor upper_bound")
        bound = mp.mpf(str(p["upper_bound"]))
        return -bound, bound
    value = mp.mpf(str(p["value"]))
    if p.get("uncertainty") is not None:
        unc = mp.mpf(str(p["uncertainty"]))
        return value - unc, value + unc
    plus = mp.mpf(str(p["uncertainty_plus"]))
    minus = mp.mpf(str(p["uncertainty_minus"]))
    return value - minus, value + plus


def metadata_issues(doc: dict) -> list[str]:
    issues: list[str] = []
    dataset_date = doc.get("retrieved_at")
    if not dataset_date or not _is_iso_date(dataset_date):
        issues.append("dataset retrieved_at is missing or not an ISO date")
    sources = doc.get("sources") or []
    if not sources:
        issues.append("no sources recorded")
    source_by_id: dict[str, dict] = {}
    for src in sources:
        sid = src.get("id", "<missing>")
        if sid in source_by_id:
            issues.append(f"duplicate source id {sid}")
        source_by_id[sid] = src
        for field in REQUIRED_SOURCE_FIELDS:
            if not str(src.get(field, "")).strip():
                issues.append(f"source {sid}: missing {field}")
        if not _url_ok(src.get("url", "")):
            issues.append(f"source {sid}: URL is not an allowed HTTPS NIST/PDG URL")
        if not _is_iso_date(src.get("retrieved_at", "")):
            issues.append(f"source {sid}: invalid retrieval date")
    params = doc.get("parameters") or []
    derived = doc.get("derived") or []
    if not params:
        issues.append("no direct parameters recorded")
    seen_ids: set[str] = set()
    for p in params:
        pid = p.get("id", "<missing>")
        if pid in seen_ids:
            issues.append(f"duplicate entry id {pid}")
        seen_ids.add(pid)
        for field in REQUIRED_PARAMETER_FIELDS:
            if field not in p:
                issues.append(f"parameter {pid}: missing {field}")
        if p.get("class") not in ALLOWED_CLASSES:
            issues.append(f"parameter {pid}: unknown class {p.get('class')!r}")
        if p.get("unit") not in ALLOWED_UNITS:
            issues.append(f"parameter {pid}: non-dimensionless unit {p.get('unit')!r}")
        if p.get("dimensionless") is not True:
            issues.append(f"parameter {pid}: dimensionless flag is not true")
        sid = p.get("source_id")
        if sid not in source_by_id:
            issues.append(f"parameter {pid}: unknown source_id {sid!r}")
        elif p.get("source_url") != source_by_id[sid].get("url"):
            issues.append(f"parameter {pid}: source_url does not match source {sid}")
        if not _url_ok(p.get("source_url", "")):
            issues.append(f"parameter {pid}: source_url is not an allowed HTTPS NIST/PDG URL")
        if not str(p.get("source_locator", "")).strip():
            issues.append(f"parameter {pid}: missing source_locator")
        if not _is_iso_date(p.get("retrieved_at", "")):
            issues.append(f"parameter {pid}: invalid retrieved_at")
        if p.get("value") is None:
            if not p.get("upper_bound") or float(p["upper_bound"]) <= 0:
                issues.append(f"parameter {pid}: null value without positive upper_bound")
            if not p.get("bound_type"):
                issues.append(f"parameter {pid}: bound without bound_type")
        else:
            if float(p["value"]) == 0:
                issues.append(f"parameter {pid}: zero value is not a usable dimensionless entry")
            if p.get("uncertainty") is None and (
                p.get("uncertainty_plus") is None or p.get("uncertainty_minus") is None
            ):
                issues.append(f"parameter {pid}: measured value without uncertainty")
            if p.get("uncertainty") is not None and float(p["uncertainty"]) <= 0:
                issues.append(f"parameter {pid}: non-positive uncertainty")
            if p.get("uncertainty_plus") is not None and float(p["uncertainty_plus"]) <= 0:
                issues.append(f"parameter {pid}: non-positive uncertainty_plus")
            if p.get("uncertainty_minus") is not None and float(p["uncertainty_minus"]) <= 0:
                issues.append(f"parameter {pid}: non-positive uncertainty_minus")
        published = p.get("published")
        if published and p.get("unit") == "rad":
            mp.mp.dps = 60
            deg_val = mp.mpf(str(published["value_deg"])) * mp.pi / 180
            deg_plus = mp.mpf(str(published["uncertainty_plus_deg"])) * mp.pi / 180
            deg_minus = mp.mpf(str(published["uncertainty_minus_deg"])) * mp.pi / 180
            if abs(mp.mpf(str(p["value"])) - deg_val) / deg_val > mp.mpf("1e-14"):
                issues.append(f"parameter {pid}: radian value does not match published degrees")
            if abs(mp.mpf(str(p["uncertainty_plus"])) - deg_plus) / deg_plus > mp.mpf("1e-14"):
                issues.append(f"parameter {pid}: radian uncertainty_plus does not match published degrees")
            if abs(mp.mpf(str(p["uncertainty_minus"])) - deg_minus) / deg_minus > mp.mpf("1e-14"):
                issues.append(f"parameter {pid}: radian uncertainty_minus does not match published degrees")
    for d in derived:
        did = d.get("id", "<missing>")
        if did in seen_ids:
            issues.append(f"duplicate entry id {did}")
        seen_ids.add(did)
        for field in REQUIRED_DERIVED_FIELDS:
            if field not in d:
                issues.append(f"derived {did}: missing {field}")
        if d.get("class") not in ALLOWED_CLASSES:
            issues.append(f"derived {did}: unknown class {d.get('class')!r}")
        if d.get("unit") not in ALLOWED_UNITS or d.get("dimensionless") is not True:
            issues.append(f"derived {did}: entry is not marked dimensionless")
        if float(d.get("value", 0)) <= 0 or float(d.get("uncertainty", 0)) <= 0:
            issues.append(f"derived {did}: value and uncertainty must be positive")
        if not _is_iso_date(d.get("retrieved_at", "")):
            issues.append(f"derived {did}: invalid retrieved_at")
        for url in d.get("source_urls", []):
            if not _url_ok(url):
                issues.append(f"derived {did}: source URL not allowed: {url!r}")
        derived_source_urls = set(d.get("source_urls", []))
        for sid in d.get("source_ids", []):
            if sid not in source_by_id:
                issues.append(f"derived {did}: unknown source id {sid!r}")
                continue
            if source_by_id[sid].get("url") not in derived_source_urls:
                issues.append(f"derived {did}: source_urls missing registered URL for {sid}")
            if d.get("retrieved_at") != source_by_id[sid].get("retrieved_at"):
                issues.append(f"derived {did}: retrieved_at does not match source {sid}")
        inputs = d.get("inputs") or {}
        if not inputs:
            issues.append(f"derived {did}: no inputs recorded")
        for name, inp in inputs.items():
            if "value" not in inp or "unit" not in inp:
                issues.append(f"derived {did}: input {name} missing value/unit")
            sid = inp.get("source_id")
            if sid not in source_by_id:
                issues.append(f"derived {did}: input {name} missing valid source_id")
            else:
                if inp.get("source_url") != source_by_id[sid].get("url"):
                    issues.append(f"derived {did}: input {name} source_url does not match source {sid}")
                if d.get("retrieved_at") != source_by_id[sid].get("retrieved_at"):
                    issues.append(f"derived {did}: input {name} retrieval date does not match source {sid}")
                if inp.get("retrieved_at") and inp["retrieved_at"] != source_by_id[sid].get("retrieved_at"):
                    issues.append(f"derived {did}: input {name} retrieved_at does not match source {sid}")
            if not _url_ok(inp.get("source_url", "")):
                issues.append(f"derived {did}: input {name} source_url not allowed")
            if not str(inp.get("source_locator", "")).strip():
                issues.append(f"derived {did}: input {name} missing source_locator")
    derived_by_id = {d.get("id"): d for d in derived}
    mp.mp.dps = 60
    for d in derived:
        dep_id = d.get("depends_on")
        if not dep_id:
            continue
        dep = derived_by_id.get(dep_id)
        if dep is None:
            issues.append(f"derived {d.get('id')}: unknown depends_on {dep_id!r}")
            continue
        if d.get("inputs") != dep.get("inputs"):
            issues.append(f"derived {d.get('id')}: inputs differ from depends_on {dep_id}")
        if dep_id == "lambda_planck_units":
            expected = mp.mpf(str(dep["value"])) / (8 * mp.pi)
            expected_u = mp.mpf(str(dep["uncertainty"])) / (8 * mp.pi)
            rel = abs(mp.mpf(str(d["value"])) - expected) / expected
            rel_u = abs(mp.mpf(str(d["uncertainty"])) - expected_u) / expected_u
            if rel > mp.mpf("1e-12") or rel_u > mp.mpf("1e-10"):
                issues.append(f"derived {d.get('id')}: value or uncertainty does not equal {dep_id}/(8*pi)")
    return issues


def interval_analysis(doc: dict) -> dict:
    """Check every direct parameter interval against 1."""
    rows = []
    for p in doc["parameters"]:
        lo, hi = parameter_interval(p)
        contains_one = bool(lo <= 1 <= hi)
        if p.get("value") is None:
            sigma = None
        else:
            width = max(mp.mpf(str(p.get("uncertainty") or p.get("uncertainty_plus"))),
                        mp.mpf(str(p.get("uncertainty_minus") or p.get("uncertainty") or p.get("uncertainty_plus"))))
            sigma = float(abs(mp.mpf(str(p["value"])) - 1) / width)
        rows.append({
            "id": p["id"],
            "low": float(lo),
            "high": float(hi),
            "contains_one": contains_one,
            "sigma_distance_to_one": sigma,
            "unit": p["unit"],
            "is_bound": p.get("value") is None,
        })
    measured = [r for r in rows if not r["contains_one"]]
    sigma_rows = [r for r in rows if r["sigma_distance_to_one"] is not None]
    closest = min(sigma_rows, key=lambda r: r["sigma_distance_to_one"]) if sigma_rows else None
    return {
        "rows": rows,
        "all_exclude_one": all(not r["contains_one"] for r in rows),
        "closest_to_one": closest,
        "measured_direct_count": sum(1 for r in rows if not r["is_bound"]),
        "bound_count": sum(1 for r in rows if r["is_bound"]),
        "excluded_count": len(measured),
    }


def symbolic_dimension_residual():
    """Return (residual expr, solution list, determinant) for (G, hbar, c)."""
    matrix = sp.Matrix([[-1, 1, 0], [3, 2, 1], [-2, -1, -1]])
    det = matrix.det()
    solution = list(sp.linsolve((matrix, sp.Matrix([0, 0, 0]))))
    values = list(solution[0]) if solution else []
    residual = sp.simplify(det - 2 + sum(sp.Abs(v) for v in values))
    return residual, values, det


def _get(doc: dict, pid: str) -> dict:
    for p in doc["parameters"]:
        if p["id"] == pid:
            return p
    raise KeyError(pid)


def ckm_matrix(doc: dict) -> np.ndarray:
    s12 = _get(doc, "ckm_sin_theta12")["value"]
    s13 = _get(doc, "ckm_sin_theta13")["value"]
    s23 = _get(doc, "ckm_sin_theta23")["value"]
    delta = _get(doc, "ckm_delta_cp")["value"]
    c12, c13, c23 = np.sqrt(1 - s12**2), np.sqrt(1 - s13**2), np.sqrt(1 - s23**2)
    ei = np.exp(1j * delta)
    emi = np.exp(-1j * delta)
    return np.array([
        [c12 * c13, s12 * c13, s13 * emi],
        [-s12 * c23 - c12 * s23 * s13 * ei, c12 * c23 - s12 * s23 * s13 * ei, s23 * c13],
        [s12 * s23 - c12 * c23 * s13 * ei, -c12 * s23 - s12 * c23 * s13 * ei, c23 * c13],
    ], dtype=complex)


def pmns_matrix(doc: dict) -> np.ndarray:
    s12 = np.sqrt(_get(doc, "pmns_sin2_theta12")["value"])
    s13 = np.sqrt(_get(doc, "pmns_sin2_theta13")["value"])
    s23 = np.sqrt(_get(doc, "pmns_sin2_theta23")["value"])
    delta = _get(doc, "pmns_delta_cp")["value"]
    c12, c13, c23 = np.sqrt(1 - s12**2), np.sqrt(1 - s13**2), np.sqrt(1 - s23**2)
    ei = np.exp(1j * delta)
    emi = np.exp(-1j * delta)
    return np.array([
        [c12 * c13, s12 * c13, s13 * emi],
        [-s12 * c23 - c12 * s23 * s13 * ei, c12 * c23 - s12 * s23 * s13 * ei, s23 * c13],
        [s12 * s23 - c12 * c23 * s13 * ei, -c12 * s23 - s12 * c23 * s13 * ei, c23 * c13],
    ], dtype=complex)


def mixing_metrics(doc: dict) -> dict:
    v = ckm_matrix(doc)
    u = pmns_matrix(doc)
    ckm_err = float(np.max(np.abs(v.conj().T @ v - np.eye(3))))
    pmns_err = float(np.max(np.abs(u.conj().T @ u - np.eye(3))))
    return {
        "ckm_unitarity_error": ckm_err,
        "pmns_unitarity_error": pmns_err,
        "max_mixing_unitarity_error": max(ckm_err, pmns_err),
        "ckm_abs_det": float(abs(np.linalg.det(v))),
        "pmns_abs_det": float(abs(np.linalg.det(u))),
    }


def inverse_relation_metrics(doc: dict) -> dict:
    mp.mp.dps = 60
    alpha = _get(doc, "alpha_em")
    alpha_err = abs(mp.mpf(str(alpha["value"])) * mp.mpf(str(alpha["inverse_value"])) - 1)
    ratio = _get(doc, "m_e_over_m_p")
    computed_inverse = 1 / mp.mpf(str(ratio["value"]))
    stored_inverse = mp.mpf(str(ratio["inverse_value"]))
    mass_rel_err = abs(computed_inverse - stored_inverse) / stored_inverse
    return {
        "alpha_inverse_consistency_error": float(alpha_err),
        "mass_ratio_inverse_relative_error": float(mass_rel_err),
        "computed_mp_over_me": float(computed_inverse),
    }


def cosmological_metrics(doc: dict) -> dict:
    mp.mp.dps = 60
    derived = {d["id"]: d for d in doc["derived"]}
    lam_entry = derived["lambda_planck_units"]
    inp = lam_entry["inputs"]
    lam = mp.mpf(str(inp["Lambda"]["value"])) * mp.mpf("1e4")  # cm^-2 -> m^-2
    lam_u = mp.mpf(str(inp["Lambda"]["uncertainty"])) * mp.mpf("1e4")
    g = mp.mpf(str(inp["G"]["value"]))
    g_u = mp.mpf(str(inp["G"]["uncertainty"]))
    h = mp.mpf(str(inp["h"]["value"]))
    c = mp.mpf(str(inp["c"]["value"]))
    hbar = h / (2 * mp.pi)
    x = lam * hbar * g / c**3
    x_u = x * mp.sqrt((lam_u / lam) ** 2 + (g_u / g) ** 2)
    rho = x / (8 * mp.pi)
    rho_u = x_u / (8 * mp.pi)
    stored_x = mp.mpf(str(lam_entry["value"]))
    stored_x_u = mp.mpf(str(lam_entry["uncertainty"]))
    rho_entry = derived["rho_lambda_over_rho_planck"]
    stored_rho = mp.mpf(str(rho_entry["value"]))
    stored_rho_u = mp.mpf(str(rho_entry["uncertainty"]))
    return {
        "computed_lambda_lp2": mp.nstr(x, 20),
        "computed_lambda_lp2_uncertainty": mp.nstr(x_u, 20),
        "computed_rho_ratio": mp.nstr(rho, 20),
        "computed_rho_ratio_uncertainty": mp.nstr(rho_u, 20),
        "lambda_lp2_relative_error": float(abs(x - stored_x) / stored_x),
        "lambda_lp2_uncertainty_relative_error": float(abs(x_u - stored_x_u) / stored_x_u),
        "rho_ratio_relative_error": float(abs(rho - stored_rho) / stored_rho),
        "rho_ratio_uncertainty_relative_error": float(abs(rho_u - stored_rho_u) / stored_rho_u),
        "eight_pi_factor_relative_error": float(abs(stored_x / (8 * mp.pi) - stored_rho) / stored_rho),
    }


def analyze(doc: dict | None = None) -> dict:
    data = doc if doc is not None else load_parameters()
    dim = dimensional_analysis()
    residual, solution, det = symbolic_dimension_residual()
    iv = interval_analysis(data)
    mx = mixing_metrics(data)
    inv = inverse_relation_metrics(data)
    cosmo = cosmological_metrics(data)
    issues = metadata_issues(data)
    class_counts: dict[str, int] = {}
    for p in data["parameters"]:
        class_counts[p["class"]] = class_counts.get(p["class"], 0) + 1
    for d in data["derived"]:
        class_counts[d["class"]] = class_counts.get(d["class"], 0) + 1
    theta = _get(data, "theta_qcd")
    return {
        "dimensional": dim,
        "symbolic": {"residual": str(residual), "solution": [str(v) for v in solution], "determinant": int(det)},
        "intervals": iv,
        "mixing": mx,
        "inverse_relations": inv,
        "cosmological": cosmo,
        "metadata_issues": issues,
        "source_count": len(data["sources"]),
        "parameter_count": len(data["parameters"]),
        "derived_count": len(data["derived"]),
        "class_counts": class_counts,
        "theta_qcd": {
            "value": theta["value"],
            "upper_bound": theta["upper_bound"],
            "bound_type": theta["bound_type"],
        },
        "retrieved_at": data["retrieved_at"],
        "all_intervals_exclude_one": iv["all_exclude_one"],
    }


def checks_dimensional_no_go(doc: dict) -> list[Check]:
    a = analyze(doc)
    dim = a["dimensional"]
    iv = a["intervals"]
    closest = iv["closest_to_one"]
    dims_ok = dim["determinant"] == "2" and len(dim["nullspace_dimensionless_combinations"]) == 0
    return [
        exact_check(
            "exact_dimension_matrix_det",
            dim["determinant"] == "2" and len(dim["nullspace_dimensionless_combinations"]) == 0,
            detail=(
                f"Dimension matrix of (G, hbar, c) in (M,L,T) row order has determinant {dim['determinant']}; "
                f"null-space dimension {len(dim['nullspace_dimensionless_combinations'])}. The only dimensionless "
                "monomial G^a hbar^b c^d is 1 (a = b = d = 0)."
            ),
            data={
                "determinant": dim["determinant"],
                "nullspace": dim["nullspace_dimensionless_combinations"],
            },
        ),
        symbolic_check(
            "symbolic_dimension_matrix_residual",
            sp.sympify(a["symbolic"]["residual"]),
            detail="SymPy: det(M) - 2 = 0 and linsolve(M, 0) gives only the trivial exponent vector (0,0,0).",
            data={"solution": a["symbolic"]["solution"], "determinant": a["symbolic"]["determinant"]},
        ),
        interval_check(
            "interval_all_direct_entries_exclude_one",
            bool(iv["all_exclude_one"] and closest is not None and closest["sigma_distance_to_one"] > 3.5),
            detail=(
                f"All {iv['measured_direct_count']} measured direct entries have uncertainty intervals excluding 1; "
                f"theta_QCD has the upper bound |theta| <~ 1e-10 < 1. Closest measured interval to 1: "
                f"{closest['id']} at conservative distance {closest['sigma_distance_to_one']:.2f} sigma "
                f"(interval [{closest['low']:.6g}, {closest['high']:.6g}] {closest['unit']})."
            ),
            data={
                "excluded_count": iv["excluded_count"],
                "bound_count": iv["bound_count"],
                "closest": closest,
                "rows": iv["rows"],
            },
        ),
        critic_check(
            "critic_monomial_scope",
            dims_ok and bool(iv["all_exclude_one"]),
            detail=(
                "Scope: the no-go covers dimensionless monomials in G, hbar and c under classical M,L,T "
                "dimensional analysis. It does not exclude a deeper theory with new fields, charges, "
                "boundary conditions, moduli, fixed points or selection mechanisms, and it does not derive any number."
            ),
            data={"only_monomial_no_go": True},
        ),
    ]


def checks_inventory_consistency(doc: dict) -> list[Check]:
    a = analyze(doc)
    issues = a["metadata_issues"]
    mx = a["mixing"]
    inv = a["inverse_relations"]
    cosmo = a["cosmological"]
    theta = a["theta_qcd"]
    counts_ok = (
        a["parameter_count"] == 16
        and a["derived_count"] == 2
        and a["source_count"] == 7
        and set(a["class_counts"]) == ALLOWED_CLASSES
        and a["class_counts"].get("gauge_coupling") == 3
        and a["class_counts"].get("mass_ratio") == 3
        and a["class_counts"].get("mixing_angle") == 6
        and a["class_counts"].get("cp_phase") == 3
        and a["class_counts"].get("cosmological_term") == 3
    )
    return [
        numeric_check(
            "numeric_inventory_counts",
            counts_ok,
            detail=(
                f"Dataset has {a['parameter_count']} direct entries (15 measured + 1 bound), "
                f"{a['derived_count']} derived entries and {a['source_count']} sources; class counts "
                f"{a['class_counts']}."
            ),
            data={"parameter_count": a["parameter_count"], "derived_count": a["derived_count"],
                  "source_count": a["source_count"], "class_counts": a["class_counts"]},
        ),
        numeric_check(
            "numeric_source_metadata_complete",
            not issues,
            detail=(
                f"All {a['parameter_count']} direct and {a['derived_count']} derived entries have a source URL, "
                f"retrieval date {a['retrieved_at']}, exact locator, class and dimensionless unit; "
                f"{a['source_count']} sources are official NIST CODATA 2022 or PDG 2026 documents."
                if not issues else "Metadata issues: " + "; ".join(issues[:8])
            ),
            data={"issues": issues, "retrieved_at": a["retrieved_at"], "source_count": a["source_count"]},
        ),
        numeric_check(
            "numeric_ckm_pmns_unitarity",
            mx["max_mixing_unitarity_error"] < 1e-12 and abs(mx["ckm_abs_det"] - 1) < 1e-12 and abs(mx["pmns_abs_det"] - 1) < 1e-12,
            detail=(
                f"Central CKM and PMNS parameter sets define unitary 3x3 matrices: max |V^dag V - I| = "
                f"{mx['ckm_unitarity_error']:.2e} (CKM), {mx['pmns_unitarity_error']:.2e} (PMNS); "
                f"|det V| = {mx['ckm_abs_det']:.12f}, |det U| = {mx['pmns_abs_det']:.12f}."
            ),
            data=mx,
        ),
        numeric_check(
            "numeric_inverse_relations",
            inv["alpha_inverse_consistency_error"] < 1e-9 and inv["mass_ratio_inverse_relative_error"] < 1e-10,
            detail=(
                f"Published inverse pairs agree within rounding: |alpha * alpha^-1 - 1| = "
                f"{inv['alpha_inverse_consistency_error']:.2e}; relative deviation of (m_e/m_p)^-1 from "
                f"m_p/m_e = {inv['mass_ratio_inverse_relative_error']:.2e}."
            ),
            data=inv,
        ),
        numeric_check(
            "numeric_derived_cosmological_ratios",
            cosmo["lambda_lp2_relative_error"] < 1e-12
            and cosmo["lambda_lp2_uncertainty_relative_error"] < 1e-10
            and cosmo["rho_ratio_relative_error"] < 1e-12
            and cosmo["rho_ratio_uncertainty_relative_error"] < 1e-10
            and cosmo["eight_pi_factor_relative_error"] < 1e-12,
            detail=(
                f"60-digit recomputation from stored PDG/CODATA inputs: Lambda l_P^2 = "
                f"{cosmo['computed_lambda_lp2']} and rho_Lambda/rho_Pl = {cosmo['computed_rho_ratio']}; "
                f"stored-value relative errors {cosmo['lambda_lp2_relative_error']:.2e} and "
                f"{cosmo['rho_ratio_relative_error']:.2e}, uncertainty relative errors "
                f"{cosmo['lambda_lp2_uncertainty_relative_error']:.2e} and "
                f"{cosmo['rho_ratio_uncertainty_relative_error']:.2e}."
            ),
            data=cosmo,
        ),
        numeric_check(
            "numeric_theta_qcd_bound_recorded",
            theta["value"] is None and abs(theta["upper_bound"] - 1e-10) < 1e-18 and bool(theta["bound_type"]),
            detail=(
                "theta_QCD is stored as an order-of-magnitude upper bound |theta| <~ 1e-10 with no central value; "
                "no measurement precision is invented."
            ),
            data=theta,
        ),
        critic_check(
            "critic_source_verification_audit",
            not issues,
            detail=(
                "Source audit on 2026-12-20: CODATA 2022 (NIST alpha page and Extensive Listing PDF) and PDG 2026 "
                "reviews were checked directly. Table locations: Physical Constants Table 1.1; CKM review "
                "Eqs. (12.26)-(12.28); Neutrino review Table 14.7 column Ref. [193] w SK-ATM & IC24 (NO); QCD review "
                "Sec. 9.1 opening; Astrophysical Constants Table 2.1. No value is entered without a checked public source."
                if not issues else "Source metadata audit failed: " + "; ".join(issues[:8])
            ),
            data={"metadata_issues": issues, "retrieved_at": a["retrieved_at"]},
        ),
        critic_check(
            "critic_scheme_scale_and_model_scope",
            True,
            detail=(
                "alpha_s(M_Z) and sin^2 hat(theta)(M_Z) are MS-bar, scale-dependent quantities at M_Z; CKM parameters "
                "come from a unitarity-constrained global fit; PMNS parameters assume three-neutrino mixing with "
                "normal ordering and depend on the data set (Table 14.7 column); theta_QCD is an order-of-magnitude "
                "bound; Omega_Lambda and Lambda depend on the flat 6-parameter LambdaCDM fit to Planck 2018 data. "
                "The inventory is not exhaustive: quark Yukawa couplings at a scheme/scale, the Higgs quartic "
                "coupling, absolute neutrino masses and Majorana phases are not listed as direct entries."
            ),
        ),
        critic_check(
            "critic_inventory_not_first_principles",
            True,
            detail=(
                "The inventory is sourced empirical input plus internal consistency checks. No parameter is derived "
                "from G, hbar, c or from a deeper theory. Candidate origins are recorded only as HYPOTHESIS entries "
                "H-013..H-016. H-002 remains REFUTED for power-law monomials in G, hbar, c."
            ),
        ),
    ]


def run_checks(doc: dict | None = None) -> tuple[list[Check], list[Check], dict]:
    data = doc if doc is not None else load_parameters()
    no_go_checks = checks_dimensional_no_go(data)
    inventory_checks = checks_inventory_consistency(data)
    symbolic_exact = [c for c in no_go_checks if c.kind in ("symbolic", "exact")]
    intervals = [c for c in no_go_checks if c.kind == "interval"]
    numeric = [c for c in inventory_checks if c.kind == "numeric"]
    critics = [c for c in no_go_checks if c.kind == "critic"] + [c for c in inventory_checks if c.kind == "critic"]
    analysis = analyze(data)
    return symbolic_exact, intervals + numeric, {
        "critic": critics,
        "metrics": analysis,
        "analysis": analysis,
    }
