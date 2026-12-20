"""Tests for T-011: sourced dimensionless Standard Model parameter inventory."""
from __future__ import annotations

import copy
import math

import mpmath as mp
import pytest

from agents.critic import CriticAgent
from experiments.exp_sm_parameters import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from physics import sm_parameters as sm
from verification.engine import VerificationEngine


def test_dataset_structure_and_sources():
    doc = sm.load_parameters()
    assert doc["retrieved_at"] == "2026-12-20"
    assert len(doc["sources"]) == 7
    assert len(doc["parameters"]) == 16
    assert len(doc["derived"]) == 2
    assert sm.metadata_issues(doc) == []

    by_id = {p["id"]: p for p in doc["parameters"]}
    assert by_id["alpha_em"]["value"] == pytest.approx(7.2973525643e-3, rel=0, abs=0)
    assert by_id["alpha_em"]["uncertainty"] == pytest.approx(1.1e-12, rel=0, abs=0)
    assert by_id["alpha_s_MZ"]["value"] == 0.118
    assert by_id["alpha_s_MZ"]["uncertainty"] == 0.0009
    assert by_id["sin2_theta_W_MS_MZ"]["value"] == 0.23122
    assert by_id["m_e_over_m_p"]["inverse_value"] == 1836.152673426
    assert by_id["theta_qcd"]["value"] is None
    assert by_id["theta_qcd"]["upper_bound"] == 1e-10
    assert by_id["theta_qcd"]["unit"] == "1"
    assert by_id["pmns_delta_cp"]["unit"] == "rad"
    assert by_id["pmns_delta_cp"]["published"]["value_deg"] == 212.0
    assert math.isclose(by_id["pmns_delta_cp"]["value"], 212.0 * math.pi / 180.0, rel_tol=1e-14)

    # Every direct and derived entry has a checked HTTPS NIST/PDG URL and retrieval date.
    for p in doc["parameters"]:
        assert p["dimensionless"] is True
        assert p["unit"] in {"1", "rad"}
        assert p["retrieved_at"] == "2026-12-20"
        assert p["source_url"].startswith("https://")
        assert p["source_locator"].strip()
    for d in doc["derived"]:
        assert d["dimensionless"] is True
        assert d["retrieved_at"] == "2026-12-20"
        assert d["source_urls"] and all(u.startswith("https://") for u in d["source_urls"])
        for inp in d["inputs"].values():
            assert inp["source_id"] and inp["source_locator"]
    for s in doc["sources"]:
        assert s["retrieved_at"] == "2026-12-20"
        assert s["url"].startswith("https://")
        assert s["checked_excerpt"].strip()


def test_metadata_validator_rejects_drifted_derived_sources_and_inputs():
    doc = sm.load_parameters()
    bad_url = copy.deepcopy(doc)
    bad_url["derived"][1]["inputs"]["Lambda"]["source_url"] = "https://pdg.lbl.gov/2026/wrong.pdf"
    issues = sm.metadata_issues(bad_url)
    assert any("does not match source" in issue for issue in issues), issues

    bad_inputs = copy.deepcopy(doc)
    bad_inputs["derived"][1]["inputs"]["Lambda"]["value"] = 1.089e-56
    issues = sm.metadata_issues(bad_inputs)
    assert any("inputs differ from depends_on" in issue for issue in issues), issues

    bad_factor = copy.deepcopy(doc)
    bad_factor["derived"][1]["value"] *= 1.01
    issues = sm.metadata_issues(bad_factor)
    assert any("does not equal lambda_planck_units/(8*pi)" in issue for issue in issues), issues

    bad_date = copy.deepcopy(doc)
    bad_date["derived"][0]["retrieved_at"] = "2026-12-19"
    issues = sm.metadata_issues(bad_date)
    assert any("retrieved_at does not match source" in issue for issue in issues), issues


def test_dimensional_no_go_and_interval_analysis():
    analysis = sm.analyze()
    assert analysis["dimensional"]["determinant"] == "2"
    assert analysis["dimensional"]["nullspace_dimensionless_combinations"] == []
    assert analysis["symbolic"]["determinant"] == 2
    assert analysis["symbolic"]["solution"] == ["0", "0", "0"]
    assert analysis["metadata_issues"] == []
    assert analysis["intervals"]["all_exclude_one"] is True
    assert analysis["intervals"]["measured_direct_count"] == 15
    assert analysis["intervals"]["bound_count"] == 1
    closest = analysis["intervals"]["closest_to_one"]
    assert closest["id"] == "pmns_delta_cp"
    assert closest["sigma_distance_to_one"] > 3.5
    # Theta_QCD is bounded away from 1 and stored without a central value.
    assert analysis["theta_qcd"]["value"] is None
    assert analysis["theta_qcd"]["upper_bound"] == 1e-10
    assert analysis["class_counts"] == {
        "gauge_coupling": 3,
        "mass_ratio": 3,
        "mixing_angle": 6,
        "cp_phase": 3,
        "cosmological_term": 3,
    }


def test_mixing_unitarity_inverse_relations_and_cosmological_derivation():
    analysis = sm.analyze()
    mx = analysis["mixing"]
    assert mx["ckm_unitarity_error"] < 1e-12
    assert mx["pmns_unitarity_error"] < 1e-12
    assert abs(mx["ckm_abs_det"] - 1) < 1e-12
    assert abs(mx["pmns_abs_det"] - 1) < 1e-12
    inv = analysis["inverse_relations"]
    assert inv["alpha_inverse_consistency_error"] < 1e-9
    assert inv["mass_ratio_inverse_relative_error"] < 1e-10
    cosmo = analysis["cosmological"]
    assert cosmo["lambda_lp2_relative_error"] < 1e-12
    assert cosmo["rho_ratio_relative_error"] < 1e-12
    assert cosmo["eight_pi_factor_relative_error"] < 1e-12
    mp.mp.dps = 60
    assert abs(mp.mpf(cosmo["computed_lambda_lp2"]) - mp.mpf("2.842160970724661e-122")) / mp.mpf("2.842160970724661e-122") < mp.mpf("1e-12")
    assert abs(mp.mpf(cosmo["computed_rho_ratio"]) - mp.mpf("1.1308599188842235e-123")) / mp.mpf("1.1308599188842235e-123") < mp.mpf("1e-12")


def test_sm_parameters_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("sm_parameters") is run
    out = run({"id": "T-011"}, {"cycle": 15})
    assert {item["claim"].id for item in out["claims"]} == {"C-SM-1", "C-SM-2"}
    engine = VerificationEngine(15)
    critic = CriticAgent(None, {})
    evaluated = []
    for item in out["claims"]:
        claim = engine.evaluate(item["claim"], item["checks"])
        issues = critic._audit(claim)
        audit = Check(
            name="critic_agent_audit",
            kind="critic",
            passed=not issues,
            essential=True,
            detail="Critic audit passed: status, evidence kinds, assumptions and scope are consistent."
            if not issues
            else "Critic audit found issues: " + "; ".join(issues),
            data={"issues": issues, "status_before": claim.status},
        )
        claim = engine.evaluate(claim, [Check.from_dict(e) for e in claim.evidence] + [audit])
        evaluated.append(claim)
    by_id = {c.id: c for c in evaluated}
    assert by_id["C-SM-1"].status == "FORMALLY_VERIFIED", by_id["C-SM-1"].notes
    assert by_id["C-SM-2"].status == "NUMERICALLY_SUPPORTED", by_id["C-SM-2"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-013", "H-014", "H-015", "H-016"}
    assert all(h["claim_id"] is None for h in hyps.values())
    assert "HYPOTHESIS" in out["theory"]["markdown"]
    assert "not a derivation" in out["theory"]["markdown"].lower()
