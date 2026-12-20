"""Tests for T-012: toy Page curve from random-unitary black-hole evaporation."""
from __future__ import annotations

import numpy as np
import pytest

from agents.critic import CriticAgent
from experiments.exp_page_curve import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from simulations import page_curve as pc
from verification.engine import VerificationEngine


def test_haar_random_unitary_is_unitary_and_reproducible():
    u1 = pc.haar_random_unitary(8, np.random.default_rng(12345))
    u2 = pc.haar_random_unitary(8, np.random.default_rng(12345))
    assert np.allclose(u1, u2, atol=0.0, rtol=0.0)
    assert np.max(np.abs(u1.conj().T @ u1 - np.eye(8))) < 1e-12
    assert abs(np.linalg.det(u1)) == pytest.approx(1.0, abs=1e-12)
    u3 = pc.haar_random_unitary(8, np.random.default_rng(12346))
    assert not np.allclose(u1, u3, atol=1e-6)


def test_single_seed_curve_dims_and_numerical_identities():
    r = pc.simulate_seed(pc.SEEDS[0])
    assert r["total_dim"] == 64
    assert r["n_qubits"] == 6
    assert r["dims_black_hole"] == [64, 32, 16, 8, 4, 2, 1]
    assert r["dims_radiation"] == [1, 2, 4, 8, 16, 32, 64]
    curve = r["radiation_entropies"]
    assert len(curve) == 7
    assert curve[0] == 0.0
    assert curve[-1] < 1e-12
    assert int(np.argmax(curve)) == 3
    # Monotone rise and fall around the Page peak.
    assert all(curve[i] < curve[i + 1] for i in range(3))
    assert all(curve[i] > curve[i + 1] for i in range(3, 6))
    # Schmidt bound and complement entropy.
    for k, s in enumerate(curve):
        assert 0.0 <= s <= min(k, 6 - k) * np.log(2.0) + 1e-12
    assert np.max(np.abs(np.array(curve) - np.array(r["black_hole_entropies"]))) < 1e-12
    assert r["max_unitarity_error"] < 1e-12
    assert r["max_global_unitarity_error"] < 1e-12
    assert r["max_norm_error"] < 1e-12
    assert r["max_total_trace_error"] < 1e-12
    assert r["max_reduced_trace_error"] < 1e-12
    assert r["max_hermiticity_error"] < 1e-12
    assert r["max_purity_error"] < 1e-10
    assert r["max_entropy_complement_error"] < 1e-10
    assert r["max_schmidt_entropy_error"] < 1e-10
    assert r["max_schmidt_bound_violation"] < 1e-10
    assert r["min_eigenvalue"] > -1e-12


def test_ensemble_page_curve_standard_error_and_turnover():
    a = pc.run_analysis()
    assert a["n_seeds"] == 24
    assert a["total_dim"] == 64
    assert a["peak_index_mean"] == 3
    assert a["page_k"] == 3
    assert a["page_dim_b"] == a["page_dim_r"] == 8
    assert a["page_emitted_fraction"] == 0.5
    assert a["all_peak_at_page_time"] is True
    assert a["all_turn_over"] is True
    assert a["all_rise_to_peak"] is True
    assert a["all_fall_after_peak"] is True
    assert 1.4 < a["peak_mean_entropy"] < 1.75
    assert 0.0 < a["peak_sem"] < 0.05
    assert a["peak_relative_sem"] < 0.10
    assert abs(a["final_mean_entropy"]) < 1e-12
    assert a["max_final_entropy"] < 1e-10
    assert all(s >= 0.0 for s in a["sem_curve"])
    assert a["max_unitarity_error"] < 1e-12
    assert a["max_global_unitarity_error"] < 1e-12
    assert a["max_purity_error"] < 1e-10
    assert a["max_entropy_complement_error"] < 1e-10
    assert a["max_schmidt_bound_violation"] < 1e-10
    # Mean curve turns over; k=3 is the unique mean maximum.
    mean = a["mean_curve"]
    assert mean[3] == max(mean)
    assert mean[0] < mean[1] < mean[2] < mean[3]
    assert mean[3] > mean[4] > mean[5] > mean[6]


def test_page_curve_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("page_curve") is run
    out = run({"id": "T-012"}, {"cycle": 16})
    assert {item["claim"].id for item in out["claims"]} == {"C-PAGE-1", "C-PAGE-2"}
    engine = VerificationEngine(16)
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
            detail=(
                "Critic audit passed: status, evidence kinds, assumptions and scope are consistent."
                if not issues
                else "Critic audit found issues: " + "; ".join(issues)
            ),
            data={"issues": issues, "status_before": claim.status},
        )
        claim = engine.evaluate(claim, [Check.from_dict(e) for e in claim.evidence] + [audit])
        evaluated.append(claim)
    by_id = {c.id: c for c in evaluated}
    assert by_id["C-PAGE-1"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-1"].notes
    assert by_id["C-PAGE-2"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-2"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-017", "H-018"}
    assert hyps["H-017"]["claim_id"] == "C-PAGE-1"
    assert hyps["H-018"]["claim_id"] is None
    markdown = out["theory"]["markdown"].lower()
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "semiclassical" in markdown
    assert "page" in markdown
