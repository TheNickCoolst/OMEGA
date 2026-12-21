"""Tests for T-012..T-020: random-unitary toy Page curve, scaling, controls, subsystems, large-N Lanczos, greybody control, tripartite information, four-party diagnostics, five-party Shannon checks, conditional/MI curves and extended partitions/larger K."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from agents.critic import CriticAgent
from experiments.exp_page_curve import (
    run,
    run_asymptotic,
    run_conditional_information_curves,
    run_extended_conditional_information_curves,
    run_greybody_four_five_party,
    run_greybody_tripartite,
    run_large_greybody_four_party,
    run_scaling,
    run_subsystems,
)
from experiments.registry import EXPERIMENTS
from mathematics.status import Check, Claim
from simulations import page_curve as pc
from verification.engine import VerificationEngine, verify_reproducibility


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


def test_t013_scaling_page_prediction_and_control():
    assert pc.page_average_entropy(4, 4) == pytest.approx(0.9223956599, abs=1e-9)
    assert pc.page_average_entropy(4, 8) == pytest.approx(1.1531380526, abs=1e-9)
    assert pc.page_average_entropy(8, 8) == pytest.approx(1.5885337608, abs=1e-9)
    assert pc.page_average_entropy(8, 16) == pytest.approx(1.8336680994, abs=1e-9)
    s = pc.run_scaling_analysis()
    assert s["k_values"] == [4, 5, 6, 7]
    assert s["n_seeds"] == 64
    assert [row["N"] for row in s["rows"]] == [16, 32, 64, 128]
    assert [row["central_indices"] for row in s["rows"]] == [[2], [2, 3], [3], [3, 4]]
    assert s["all_turn_over"] is True
    assert s["all_peaks_central"] is True
    assert s["all_rise_to_peak"] is True
    assert s["all_fall_after_peak"] is True
    assert s["max_abs_deficit_residual"] <= pc.MAX_ABS_DEFICIT_RESIDUAL
    assert s["max_abs_deficit_z"] <= pc.MAX_ABS_DEFICIT_Z
    assert s["even_residual_decreasing"] is True
    assert s["odd_residual_decreasing"] is True
    assert s["max_schmidt_bound_violation"] < 1e-10
    assert s["max_final_entropy"] < 1e-10
    assert s["max_unitarity_error"] < 1e-12
    assert s["max_global_unitarity_error"] < 1e-12
    assert s["max_purity_error"] < 1e-10
    assert s["max_entropy_complement_error"] < 1e-10
    for row in s["rows"]:
        assert row["central_sem"] > 0.0
        assert row["central_sem"] <= 0.10 * row["central_mean_entropy"]

    c = pc.run_control_analysis()
    assert c["n_seeds"] == 64
    assert c["total_dim"] == 64
    assert c["all_monotone_nondecreasing"] is True
    assert c["all_turn_over"] is False
    assert c["turnover_seed_count"] == 0
    assert c["final_mean_entropy"] > pc.CONTROL_MIN_FINAL_ENTROPY
    assert c["final_max_purity"] < pc.CONTROL_MAX_FINAL_PURITY
    assert c["max_purity_error"] > pc.CONTROL_MIN_PURITY_ERROR
    assert c["final_mean_purity"] < pc.CONTROL_MAX_MEAN_FINAL_PURITY
    assert c["max_unitarity_error"] < 1e-12
    assert c["max_norm_error"] < 1e-12
    # Deterministic control replay with the same seed.
    c1 = pc.simulate_reset_control(pc.SEEDS[0])
    c2 = pc.simulate_reset_control(pc.SEEDS[0])
    assert c1["radiation_entropies"] == c2["radiation_entropies"]
    assert c1["purities"] == c2["purities"]


def test_t013_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("page_curve_scaling") is run_scaling
    out = run_scaling({"id": "T-013"}, {"cycle": 17})
    assert {item["claim"].id for item in out["claims"]} == {"C-PAGE-3", "C-PAGE-4"}
    engine = VerificationEngine(17)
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
    assert by_id["C-PAGE-3"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-3"].notes
    assert by_id["C-PAGE-4"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-4"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-019", "H-020"}
    assert hyps["H-019"]["claim_id"] == "C-PAGE-3"
    assert hyps["H-020"]["claim_id"] == "C-PAGE-4"
    markdown = out["theory"]["markdown"].lower()
    assert "toy model only" in markdown
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "page" in markdown
    assert "reset" in markdown


def test_t014_subsystem_seed_identities_and_control():
    seed = pc.SUBSYS_SEEDS[0]
    ref = pc.simulate_seed(seed, 6, 2)
    ref_ctrl = pc.simulate_reset_control(seed, 6, 2)
    sub = pc.simulate_subsystem_seed(seed, 6, 2, steps=(2, 4, 6))
    assert sub["steps"] == [2, 4, 6]
    for row in sub["rows"]:
        k = row["k"]
        assert abs(row["s_ab"] - ref["radiation_entropies"][k]) < 1e-10
        assert abs(row["ctrl_s_ab"] - ref_ctrl["radiation_entropies"][k]) < 1e-10
        assert row["complement_error"] < 1e-10
        assert row["purity_identity_error"] < 1e-12
        assert row["purity_bound_violation"] < 1e-12
        assert row["subadditivity_violation"] < 1e-10
        assert row["araki_lieb_violation"] < 1e-10
        assert abs(row["i_ab"] - (row["s_a"] + row["s_b"] - row["s_ab"])) < 1e-12
        assert abs(row["ctrl_i_ab"]) < 1e-12
        assert row["ctrl_purity_factorization_error"] < 1e-12
        assert row["ctrl_entropy_additivity_error"] < 1e-12
        assert row["p_a"] > row["maximally_mixed_purity_a"]
        assert row["p_b"] > row["maximally_mixed_purity_b"]
        assert row["dim_a"] == row["dim_b"] == 2 ** (k // 2)
    # Deterministic replay.
    sub2 = pc.simulate_subsystem_seed(seed, 6, 2, steps=(2, 4, 6))
    assert sub["rows"] == sub2["rows"]
    with pytest.raises(ValueError):
        pc.simulate_subsystem_seed(seed, 6, 2, steps=(3,))


def test_t014_subsystem_analysis_and_scan():
    a = pc.run_subsystem_analysis()
    assert a["n_seeds"] == 64
    assert a["steps"] == [2, 4, 6]
    assert [row["k"] for row in a["rows"]] == [2, 4, 6]
    assert [row["dim_a"] for row in a["rows"]] == [2, 4, 8]
    assert a["successive_i_increase"] is True
    for row in a["rows"]:
        threshold = pc.SUBSYS_MIN_I_PRE_PAGE if row["k"] == 2 else pc.SUBSYS_MIN_I_POST_PAGE
        assert row["i_ab"]["min"] > threshold
        assert row["i_ab"]["sem"] > 0.0
        assert row["i_ab"]["relative_sem"] <= pc.SUBSYS_MAX_MEAN_RELATIVE_SEM
        assert row["all_seed_i_positive"] is True
        assert row["all_seed_purity_above_mm"] is True
        assert row["purity_excess_min_a"] >= pc.SUBSYS_PURITY_MARGIN
        assert row["purity_excess_min_b"] >= pc.SUBSYS_PURITY_MARGIN
        assert row["ctrl_i_abs_max"] <= pc.SUBSYS_MAX_ABS_I_CONTROL
    assert a["max_complement_error"] < 1e-10
    assert a["max_purity_identity_error"] < 1e-12
    assert a["max_ctrl_purity_factorization_error"] < 1e-12
    assert a["max_ctrl_entropy_additivity_error"] < 1e-12
    assert a["rows"][0]["i_ab"]["mean"] < a["rows"][1]["i_ab"]["mean"] < a["rows"][2]["i_ab"]["mean"]

    sc = pc.run_subsystem_scan_analysis()
    assert sc["k_values"] == [4, 5, 6, 7]
    assert [row["N"] for row in sc["rows"]] == [16, 32, 64, 128]
    assert [row["k"] for row in sc["rows"]] == [4, 4, 6, 6]
    assert sc["max_ctrl_i_abs"] <= pc.SUBSYS_MAX_ABS_I_CONTROL
    assert sc["max_complement_error"] < 1e-10
    for row in sc["rows"]:
        assert row["all_seed_i_above_threshold"] is True
        assert row["all_seed_purity_above_mm"] is True
        assert row["ctrl_i_abs_max"] <= pc.SUBSYS_MAX_ABS_I_CONTROL
        assert row["i_ab"]["relative_sem"] <= pc.SUBSYS_MAX_MEAN_RELATIVE_SEM


def test_t014_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("page_curve_subsystems") is run_subsystems
    out = run_subsystems({"id": "T-014"}, {"cycle": 18})
    assert {item["claim"].id for item in out["claims"]} == {"C-PAGE-5", "C-PAGE-6"}
    engine = VerificationEngine(18)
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
    assert by_id["C-PAGE-5"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-5"].notes
    assert by_id["C-PAGE-6"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-6"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-021", "H-022"}
    assert hyps["H-021"]["claim_id"] == "C-PAGE-5"
    assert hyps["H-022"]["claim_id"] == "C-PAGE-6"
    markdown = out["theory"]["markdown"].lower()
    assert "toy model only" in markdown
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "mutual information" in markdown
    assert "reset" in markdown


def test_t015_lanczos_matches_dense_and_matrix_free_identities():
    seed = pc.SEEDS[0]
    dense = pc.simulate_seed(seed, 4, 2)
    mf = pc.simulate_seed_matrix_free(seed, 4, 2)
    assert mf["total_dim"] == 16
    assert len(mf["radiation_entropies"]) == 5
    for s_dense, s_mf in zip(dense["radiation_entropies"], mf["radiation_entropies"]):
        assert abs(s_dense - s_mf) < 1e-12
    for s_dense, s_mf in zip(dense["black_hole_entropies"], mf["black_hole_entropies"]):
        assert abs(s_dense - s_mf) < 1e-12
    assert mf["max_unitarity_error"] < 1e-12
    assert mf["max_norm_error"] < 1e-12
    assert mf["max_entropy_complement_error"] < 1e-12
    assert mf["max_trace_error"] < 1e-10
    assert mf["max_purity_identity_error"] < 1e-10
    assert abs(mf["min_trace_ritz"] - 1.0) < 1e-10
    # Deterministic replay.
    mf2 = pc.simulate_seed_matrix_free(seed, 4, 2)
    assert mf["radiation_entropies"] == mf2["radiation_entropies"]

    # Large-N one-seed curve at N=256 (K=8).
    big = pc.simulate_seed_matrix_free(seed, 8, 2)
    assert big["total_dim"] == 256
    curve = big["radiation_entropies"]
    assert len(curve) == 9
    assert curve[0] == 0.0
    assert curve[-1] < 1e-12
    assert int(np.argmax(curve)) == 4
    assert all(curve[i] <= curve[i + 1] + 1e-12 for i in range(4))
    assert all(curve[i] >= curve[i + 1] - 1e-12 for i in range(4, 8))
    for k, s in enumerate(curve):
        assert 0.0 <= s <= min(k, 8 - k) * np.log(2.0) + 1e-12
    assert big["max_krylov_dim"] <= 16
    assert big["max_unitarity_error"] < 1e-12
    assert big["max_entropy_complement_error"] < 1e-10

    # Direct Lanczos entropy matches dense SVD on a small bipartite state.
    rng = np.random.default_rng(7)
    mat = rng.normal(size=(8, 4)) + 1j * rng.normal(size=(8, 4))
    mat = mat / np.linalg.norm(mat)
    s_lanczos, info = pc.lanczos_schmidt_entropy(mat, seed=11)
    assert abs(s_lanczos - pc.entropy_from_schmidt(mat)) < 1e-12
    assert info["krylov_dim"] <= 4


def test_t015_fixed_partition_control_and_crosscheck():
    seed = pc.SEEDS[0]
    c = pc.simulate_fixed_partition_control(seed, 6, 2)
    assert c["total_dim"] == 64
    assert len(c["radiation_entropies"]) == 7
    assert max(abs(s) for s in c["radiation_entropies"]) < 1e-12
    assert max(abs(p - 1.0) for p in c["radiation_purities"]) < 1e-12
    assert c["max_cross_partition_coupling"] == 0.0
    assert c["max_unitarity_error"] < 1e-12
    assert c["max_norm_error"] < 1e-12
    c2 = pc.simulate_fixed_partition_control(seed, 6, 2)
    assert c["radiation_entropies"] == c2["radiation_entropies"]

    x = pc.run_lanczos_dense_crosscheck(seeds=pc.SEEDS[:4], k_values=(4, 5))
    assert x["max_abs_entropy_diff"] < 1e-12
    assert x["max_pure_state_purity_diff"] < 1e-12

    f = pc.run_fixed_partition_analysis(seeds=pc.SEEDS[:4], k_values=(4, 5, 6))
    assert f["k_values"] == [4, 5, 6]
    assert f["max_abs_entropy"] < 1e-12
    assert f["max_purity_error"] < 1e-12
    assert f["max_unitarity_error"] < 1e-12
    assert f["max_cross_partition_coupling"] == 0.0


def test_t015_asymptotic_analysis_small_ensemble():
    a = pc.run_asymptotic_analysis(seeds=pc.SEEDS[:8], k_values=(4, 5, 6, 7, 8, 9))
    assert a["k_values"] == [4, 5, 6, 7, 8, 9]
    assert [row["N"] for row in a["rows"]] == [16, 32, 64, 128, 256, 512]
    assert [row["K"] for row in a["large_rows"]] == [8, 9]
    assert a["all_turn_over"] is True
    assert a["all_peaks_central"] is True
    assert a["all_rise_to_peak"] is True
    assert a["all_fall_after_peak"] is True
    assert a["max_final_entropy"] < 1e-10
    assert a["max_schmidt_bound_violation"] < 1e-10
    assert a["max_unitarity_error"] < 1e-12
    assert a["max_entropy_complement_error"] < 1e-10
    assert a["max_krylov_dim"] <= 32
    for row in a["rows"]:
        assert row["central_sem"] > 0.0
        assert row["central_sem"] <= 0.10 * row["central_mean_entropy"]


def test_t015_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("page_curve_asymptotic") is run_asymptotic
    out = run_asymptotic({"id": "T-015"}, {"cycle": 19})
    assert {item["claim"].id for item in out["claims"]} == {"C-PAGE-7", "C-PAGE-8"}
    engine = VerificationEngine(19)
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
    assert by_id["C-PAGE-7"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-7"].notes
    assert by_id["C-PAGE-8"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-8"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-023", "H-024"}
    assert hyps["H-023"]["claim_id"] == "C-PAGE-7"
    assert hyps["H-024"]["claim_id"] == "C-PAGE-8"
    markdown = out["theory"]["markdown"].lower()
    assert "toy model only" in markdown
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "lanczos" in markdown
    assert "fixed-partition" in markdown
    assert "page" in markdown


def test_t016_greybody_simulation_and_small_ensemble():
    seed = pc.SEEDS[0]
    mixed = pc.simulate_seed_greybody(seed, 6, 2, p_mix=0.5)
    assert mixed["total_dim"] == 64
    assert len(mixed["radiation_entropies"]) == 7
    assert len(mixed["branches"]) == 6
    assert mixed["mixing_steps"] + mixed["suppressed_steps"] == 6
    assert mixed["max_unitarity_error"] < 1e-12
    assert mixed["max_norm_error"] < 1e-12
    assert mixed["max_entropy_complement_error"] < 1e-10
    assert mixed["max_purity_identity_error"] < 1e-10
    assert mixed["max_trace_error"] < 1e-10
    assert abs(mixed["radiation_purities"][-1] - 1.0) < 1e-10

    full = pc.simulate_seed_greybody(seed, 6, 2, p_mix=1.0)
    assert full["mixing_steps"] == 6 and full["suppressed_steps"] == 0
    zero = pc.simulate_seed_greybody(seed, 6, 2, p_mix=0.0)
    assert zero["mixing_steps"] == 0 and zero["suppressed_steps"] == 6
    assert max(abs(x) for x in zero["radiation_entropies"]) < 1e-12
    assert max(abs(p - 1.0) for p in zero["radiation_purities"]) < 1e-12

    repeat = pc.simulate_seed_greybody(seed, 6, 2, p_mix=0.5)
    assert mixed["radiation_entropies"] == repeat["radiation_entropies"]
    assert mixed["branches"] == repeat["branches"]

    dense = pc.simulate_seed_greybody_dense(seed, 6, 2, p_mix=0.5)
    assert max(abs(a - b) for a, b in zip(dense["radiation_entropies"], mixed["radiation_entropies"])) < 1e-10
    assert max(abs(a - b) for a, b in zip(dense["black_hole_entropies"], mixed["black_hole_entropies"])) < 1e-10

    x = pc.run_greybody_crosscheck(seeds=pc.SEEDS[:3], k_values=(4, 5), p_values=(1.0, 0.5, 0.25))
    assert x["max_abs_entropy_diff"] < 1e-10
    assert len(x["rows"]) == 6

    g = pc.run_greybody_analysis(seeds=pc.SEEDS[:6], k_values=(6,), p_grid=(1.0, 0.5, 0.0))
    assert [row["p_mix"] for row in g["rows"]] == [1.0, 0.5, 0.0]
    central = [row["central_mean_entropy"] for row in g["rows"]]
    assert central[0] > central[1] > central[2] >= 0.0
    assert central[2] < 1e-12
    assert g["max_final_entropy"] < 1e-10
    assert g["max_final_purity_error"] < 1e-10
    assert g["max_unitarity_error"] < 1e-12
    assert g["max_norm_error"] < 1e-12
    assert g["max_entropy_complement_error"] < 1e-10
    for row in g["rows"]:
        assert row["n_seeds"] == 6
        if row["p_mix"] > 0:
            assert row["central_sem"] > 0.0


def test_t016_tripartite_small_ensemble():
    seed = pc.SEEDS[0]
    r = pc.simulate_tripartite_seed(seed, 6, 2)
    assert r["steps"] == [2, 4, 6]
    assert len(r["rows"]) == 3
    for row in r["rows"]:
        assert row["split_a"] == row["k"] // 2
        assert row["split_b"] == row["k"] - row["split_a"]
        assert row["dim_a"] == 2 ** row["split_a"]
        assert row["dim_b"] == 2 ** row["split_b"]
        assert row["dim_c"] == 2 ** (6 - row["k"])
        assert row["complement_identity_error"] < 1e-10
        assert row["matrix_error"] < 1e-10
        assert row["lanczos_dense_error"] < 1e-10
        assert abs(row["i3"]) < 1e-10
        assert row["norm_error"] < 1e-10
        assert row["subadditivity_violation"] < 1e-10
        assert row["araki_lieb_violation"] < 1e-10
    last = r["rows"][-1]
    assert last["k"] == 6
    assert last["dim_c"] == 1
    assert abs(last["i_ac"]) < 1e-10

    tr = pc.run_tripartite_analysis(seeds=pc.SEEDS[:6], k_values=(6,))
    assert len(tr["rows"]) == 3
    assert tr["max_abs_i3"] < 1e-10
    assert tr["complement_identity_error"] < 1e-10
    assert tr["matrix_error"] < 1e-10
    assert tr["norm_error"] < 1e-10
    assert tr["subadditivity_violation"] < 1e-10
    assert tr["araki_lieb_violation"] < 1e-10
    assert tr["lanczos_dense_error"] < 1e-10
    by_k = {row["k"]: row for row in tr["rows"]}
    assert by_k[4]["i_ab"]["mean"] > 0.0
    assert by_k[4]["i_ac"]["mean"] > 0.0
    assert by_k[6]["i_ab"]["mean"] > 0.0
    assert abs(by_k[6]["i_ac"]["mean"]) < 1e-10
    assert abs(by_k[4]["i_ab"]["mean"] + by_k[4]["i_ac"]["mean"] - by_k[4]["i_a_bc"]["mean"]) < 1e-10


def test_t016_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("page_curve_greybody_tripartite") is run_greybody_tripartite
    out = run_greybody_tripartite({"id": "T-016"}, {"cycle": 20})
    assert {item["claim"].id for item in out["claims"]} == {"C-PAGE-9", "C-PAGE-10"}
    engine = VerificationEngine(20)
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
    assert by_id["C-PAGE-9"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-9"].notes
    assert by_id["C-PAGE-10"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-10"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]

    hyps = {h["id"]: h for h in out["hypotheses"]}
    assert set(hyps) == {"H-026", "H-027"}
    assert hyps["H-026"]["claim_id"] == "C-PAGE-9"
    assert hyps["H-027"]["claim_id"] == "C-PAGE-10"
    markdown = out["theory"]["markdown"].lower()
    assert "toy model only" in markdown
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "p_mix" in markdown
    assert "greybody" in markdown
    assert "tripartite" in markdown


def test_t017_fast_first_step_and_large_greybody_small_ensemble():
    seed = pc.SEEDS[0]
    mixed = pc.simulate_seed_greybody(seed, 6, 2, 0.5, fast_first_step=True)
    dense = pc.simulate_seed_greybody_dense(seed, 6, 2, 0.5, fast_first_step=True)
    assert len(mixed["radiation_entropies"]) == 7
    assert mixed["mixing_steps"] + mixed["suppressed_steps"] == 6
    assert mixed["max_norm_error"] < 1e-12
    assert mixed["max_entropy_complement_error"] < 1e-10
    assert max(abs(a - b) for a, b in zip(mixed["radiation_entropies"], dense["radiation_entropies"])) < 1e-10
    assert max(abs(a - b) for a, b in zip(mixed["black_hole_entropies"], dense["black_hole_entropies"])) < 1e-10

    full = pc.simulate_seed_greybody(seed, 6, 2, 1.0, fast_first_step=True)
    states = pc._unitary_trajectory_fast(seed, 6, 2)
    for k in range(1, 7):
        psi = states[k]
        rho_r = pc._reduce_radiation_axes(psi, k, 2, range(1, k + 1))
        s_r = pc.entropy_from_density(rho_r)
        assert abs(s_r - full["radiation_entropies"][k]) < 1e-10

    x = pc.run_greybody_crosscheck(
        seeds=pc.SEEDS[:3], k_values=(4, 5), p_values=(1.0, 0.5, 0.25), fast_first_step=True
    )
    assert x["fast_first_step"] is True
    assert x["max_abs_entropy_diff"] < 1e-10

    g = pc.run_greybody_analysis(
        seeds=pc.SEEDS[:6], k_values=(6, 10), p_grid=(1.0, 0.5, 0.0), fast_first_step=True
    )
    assert g["fast_first_step"] is True
    assert g["k_values"] == [6, 10]
    for K in (6, 10):
        rows = [row for row in g["rows"] if row["K"] == K]
        assert [row["p_mix"] for row in rows] == [1.0, 0.5, 0.0]
        central = [row["central_mean_entropy"] for row in rows]
        assert central[0] > central[1] > central[2] >= 0.0
        assert central[2] < 1e-12
    assert g["max_final_entropy"] < 1e-10
    assert g["max_final_purity_error"] < 1e-10
    assert g["max_unitarity_error"] < 1e-12
    assert g["max_norm_error"] < 1e-12
    assert g["max_entropy_complement_error"] < 1e-10


def test_t017_four_party_small_ensemble_and_crosscheck():
    seed = pc.SEEDS[0]
    r = pc.simulate_four_party_seed(seed, 7, 2)
    assert r["steps"] == [6]
    row = r["rows"][0]
    assert row["blocks"] == [2, 2, 2]
    assert row["dim_d"] == 2
    assert len(row["ssa_residuals"]) == 12
    assert len(row["mi"]) == 6
    assert row["min_ssa_residual"] > 0.0
    assert row["max_ssa_violation"] < 1e-10
    assert row["pair_complement_error"] < 1e-10
    assert row["matrix_error"] < 1e-10
    assert row["lanczos_dense_error"] < 1e-10
    assert row["norm_error"] < 1e-10
    assert row["subadditivity_violation"] < 1e-10
    assert row["identity_relation_error"] < 1e-10
    assert abs(row["combo_residual"] + row["i3"]) < 1e-10
    assert row["i3"] < 0.0
    assert all(v > 0.0 for v in row["mi"].values())

    dense = pc.simulate_four_party_dense(seed, 5, 2, steps=(4,))
    drow = dense["rows"][0]
    assert drow["blocks"] == [1, 1, 2]
    assert len(drow["s_subsets_dense"]) == 14
    assert drow["max_lanczos_dense_diff"] < 1e-10
    assert drow["complement_identity_error"] < 1e-10
    assert drow["matrix_error"] < 1e-10
    assert drow["max_ssa_violation"] < 1e-10
    assert drow["subadditivity_violation"] < 1e-10
    assert all(v > 0.0 for v in drow["ssa_residuals"].values())

    x = pc.run_four_party_crosscheck(seeds=pc.SEEDS[:3])
    assert x["max_lanczos_dense_diff"] < 1e-10
    assert x["max_complement_identity_error"] < 1e-10
    assert x["max_ssa_violation"] < 1e-10
    assert x["max_subadditivity_violation"] < 1e-10

    fp = pc.run_four_party_analysis(seeds=pc.SEEDS[:6], k_values=(7, 8))
    assert fp["k_values"] == [7, 8]
    assert len(fp["rows"]) == 2
    assert fp["max_ssa_violation"] < 1e-10
    assert fp["max_subadditivity_violation"] < 1e-10
    assert fp["max_araki_lieb_violation"] < 1e-10
    assert fp["max_pair_complement_error"] < 1e-10
    assert fp["max_matrix_error"] < 1e-10
    assert fp["max_lanczos_dense_error"] < 1e-10
    assert fp["min_ssa_residual"] > 0.0
    for row in fp["rows"]:
        assert row["n_seeds"] == 6
        assert row["i3"]["mean"] < 0.0
        assert row["i3"]["sem"] > 0.0
        assert all(v["sem"] > 0.0 for v in row["ssa_residuals"].values())
        assert all(v["sem"] > 0.0 and v["mean"] > 0.0 for v in row["pair_mutual_informations"].values())
        assert abs(row["identity_relation_error"]) < 1e-10


def test_t017_experiment_registered_and_claims_evaluated():
    """Validate T-017 claims from verified memory instead of repeating the 105 s ensemble.

    The full fresh T-017 run plus reproducibility-hash check is executed by
    scripts/verify_all.py in the same CI verification sweep, so this test keeps
    the registration, status, evidence, critic-audit, hypothesis and scope
    assertions while avoiding a duplicate slow computation inside pytest.
    """
    assert EXPERIMENTS.get("page_curve_large_greybody_four_party") is run_large_greybody_four_party
    root = Path(__file__).resolve().parents[1]
    stored = json.loads((root / "memory" / "verified_results.json").read_text(encoding="utf-8"))
    claims = {c["id"]: c for c in stored["claims"]}
    assert {"C-PAGE-11", "C-PAGE-12"} <= set(claims)
    engine = VerificationEngine(21)
    critic = CriticAgent(None, {})
    evaluated = []
    for claim_id in ("C-PAGE-11", "C-PAGE-12"):
        old = claims[claim_id]
        fresh_claim = Claim(
            id=old["id"],
            title=old["title"],
            statement=old["statement"],
            assumptions=list(old.get("assumptions", [])),
            scope=old.get("scope", ""),
            task_id=old.get("task_id", ""),
            hypothesis_id=old.get("hypothesis_id", ""),
            notes=old.get("notes", ""),
        )
        claim = engine.evaluate(fresh_claim, [Check.from_dict(e) for e in old.get("evidence", [])])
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
    assert by_id["C-PAGE-11"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-11"].notes
    assert by_id["C-PAGE-12"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-12"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
    for claim in evaluated:
        assert verify_reproducibility(claim) is True

    hyps = {h["id"]: h for h in json.loads((root / "hypotheses" / "registry.json").read_text(encoding="utf-8"))["hypotheses"]}
    assert {"H-028", "H-029"} <= set(hyps)
    assert hyps["H-028"]["claim_id"] == "C-PAGE-11"
    assert hyps["H-029"]["claim_id"] == "C-PAGE-12"
    markdown = next((root / "theories").glob("T-017-*.md")).read_text(encoding="utf-8").lower()
    assert "toy model only" in markdown
    assert "does not resolve" in markdown
    assert "hypothesis" in markdown
    assert "p_mix" in markdown
    assert "four-party" in markdown
    assert "greybody" in markdown


def test_t018_greybody_four_party_small_ensemble_and_crosscheck():
    seed = pc.SEEDS[0]
    r = pc.simulate_greybody_four_party_seed(seed, 7, 2, p_mix=0.5)
    assert r["steps"] == [6]
    row = r["rows"][0]
    assert row["blocks"] == [2, 2, 2]
    assert row["dim_d"] == 2
    assert len(row["ssa_residuals"]) == 12
    assert len(row["mi"]) == 6
    assert row["min_ssa_residual"] > 0.0
    assert row["max_ssa_violation"] < 1e-10
    assert row["pair_complement_error"] < 1e-10
    assert row["matrix_error"] < 1e-10
    assert row["lanczos_dense_error"] < 1e-10
    assert row["norm_error"] < 1e-10
    assert row["subadditivity_violation"] < 1e-10
    assert row["araki_lieb_violation"] < 1e-10
    assert row["identity_relation_error"] < 1e-10
    assert abs(row["combo_residual"] + row["i3"]) < 1e-10
    assert row["i3"] < 0.0
    assert all(v > 0.0 for v in row["mi"].values())
    assert r["max_unitarity_error"] < 1e-12
    assert r["max_norm_error"] < 1e-12

    full = pc.simulate_greybody_four_party_seed(seed, 7, 2, p_mix=1.0)
    unitary = pc.simulate_four_party_seed(seed, 7, 2)
    full_row = full["rows"][0]
    unitary_row = unitary["rows"][0]
    assert max(abs(full_row["s_subsets"][key] - unitary_row["s_subsets"][key]) for key in full_row["s_subsets"]) < 1e-10
    assert abs(full_row["i3"] - unitary_row["i3"]) < 1e-10

    zero = pc.simulate_greybody_four_party_seed(seed, 7, 2, p_mix=0.0)
    zrow = zero["rows"][0]
    assert abs(zrow["min_ssa_residual"]) < 1e-12
    assert abs(zrow["i3"]) < 1e-12
    assert all(abs(v) < 1e-12 for v in zrow["mi"].values())

    dense = pc.simulate_greybody_four_party_dense(seed, 5, 2, p_mix=0.5, steps=(4,))
    drow = dense["rows"][0]
    assert drow["blocks"] == [1, 1, 2]
    assert len(drow["s_subsets_dense"]) == 14
    assert drow["max_lanczos_dense_diff"] < 1e-10
    assert drow["complement_identity_error"] < 1e-10
    assert drow["matrix_error"] < 1e-10
    assert drow["max_ssa_violation"] < 1e-10
    assert drow["subadditivity_violation"] < 1e-10
    assert drow["araki_lieb_violation"] < 1e-10
    assert all(v > 0.0 for v in drow["ssa_residuals"].values())

    x = pc.run_t018_dense_crosscheck(seeds=pc.SEEDS[:2], k_values=(5, 6, 7), p_values=pc.T018_P_GRID)
    assert len(x["four_rows"]) == 15
    assert len(x["five_rows"]) == 15
    assert x["four_max_lanczos_dense_diff"] < 1e-10
    assert x["four_max_complement_identity_error"] < 1e-10
    assert x["four_max_subadditivity_violation"] < 1e-10
    assert x["five_max_lanczos_dense_diff"] < 1e-10
    assert x["five_max_complement_identity_error"] < 1e-10
    assert x["five_max_chain_rule_error"] < 1e-10
    assert x["five_max_ssa_violation"] < 1e-10
    assert x["five_max_pair_subadditivity_violation"] < 1e-10
    assert x["five_max_araki_lieb_violation"] < 1e-10

    fp = pc.run_greybody_four_party_analysis(seeds=pc.SEEDS[:4], k_values=(7, 8), p_grid=pc.T018_P_GRID)
    assert fp["k_values"] == [7, 8]
    assert len(fp["rows"]) == 10
    assert fp["max_ssa_violation"] < 1e-10
    assert fp["max_subadditivity_violation"] < 1e-10
    assert fp["max_araki_lieb_violation"] < 1e-10
    assert fp["max_pair_complement_error"] < 1e-10
    assert fp["max_matrix_error"] < 1e-10
    assert fp["max_lanczos_dense_error"] < 1e-10
    assert fp["max_unitarity_error"] < 1e-12
    assert fp["max_trajectory_norm_error"] < 1e-12
    for row in fp["rows"]:
        assert row["n_seeds"] == 4
        assert abs(row["identity_relation_error"]) < 1e-10
        if row["p_mix"] == 0.0:
            assert abs(row["min_ssa"]["mean"]) < 1e-12
            assert abs(row["i3"]["mean"]) < 1e-12
        else:
            assert row["min_ssa"]["mean"] > 0.0
            assert row["min_pair_mi"]["mean"] > 0.0
            assert row["i3"]["mean"] < 0.0
            assert all(v["mean"] > 0.0 for v in row["pair_mutual_informations"].values())


def test_t018_five_party_small_ensemble_and_crosscheck():
    seed = pc.SEEDS[0]
    f = pc.simulate_five_party_seed(seed, 7, 2, p_mix=0.5)
    assert f["steps"] == [6]
    row = f["rows"][0]
    assert row["blocks"] == [1, 1, 2, 2]
    assert row["dim_d"] == 2
    assert row["n_pair_subadditivity_checks"] == 90
    assert row["n_ssa_checks"] == 195
    assert row["n_araki_lieb_checks"] == 90
    assert row["min_ssa_residual"] > 0.0
    assert row["max_ssa_violation"] < 1e-10
    assert row["max_pair_subadditivity_violation"] < 1e-10
    assert row["min_pair_subadditivity_residual"] > 0.0
    assert row["max_araki_lieb_violation"] < 1e-10
    assert row["max_chain_rule_error"] < 1e-10
    assert row["matrix_error"] < 1e-10
    assert row["lanczos_dense_error"] < 1e-10
    assert row["norm_error"] < 1e-10
    assert len(row["pair_mutual_informations"]) == 10
    assert all(v > 0.0 for v in row["pair_mutual_informations"].values())
    assert f["max_unitarity_error"] < 1e-12
    assert f["max_norm_error"] < 1e-12

    zero = pc.simulate_five_party_seed(seed, 7, 2, p_mix=0.0)
    zrow = zero["rows"][0]
    assert abs(zrow["min_ssa_residual"]) < 1e-12
    assert abs(zrow["min_pair_subadditivity_residual"]) < 1e-12
    assert abs(zrow["min_araki_lieb_residual"]) < 1e-12
    assert all(abs(v) < 1e-12 for v in zrow["pair_mutual_informations"].values())

    dense = pc.simulate_five_party_dense(seed, 5, 2, p_mix=0.5, steps=(4,))
    drow = dense["rows"][0]
    assert drow["blocks"] == [1, 1, 1, 1]
    assert len(drow["s_subsets_dense"]) == 30
    assert drow["max_lanczos_dense_diff"] < 1e-10
    assert drow["complement_identity_error"] < 1e-10
    assert drow["matrix_error"] < 1e-10
    assert drow["max_ssa_violation"] < 1e-10
    assert drow["max_pair_subadditivity_violation"] < 1e-10
    assert drow["max_araki_lieb_violation"] < 1e-10
    assert drow["max_chain_rule_error"] < 1e-10
    assert drow["min_ssa_residual"] > 0.0
    assert all(v > 0.0 for v in drow["pair_mutual_informations"].values())

    f5 = pc.run_five_party_analysis(seeds=pc.SEEDS[:4], k_values=(7,), p_grid=pc.T018_P_GRID)
    assert f5["k_values"] == [7]
    assert len(f5["rows"]) == 5
    assert f5["max_ssa_violation"] < 1e-10
    assert f5["max_pair_subadditivity_violation"] < 1e-10
    assert f5["max_araki_lieb_violation"] < 1e-10
    assert f5["max_chain_rule_error"] < 1e-10
    assert f5["max_matrix_error"] < 1e-10
    assert f5["max_lanczos_dense_error"] < 1e-10
    assert f5["max_unitarity_error"] < 1e-12
    assert f5["max_trajectory_norm_error"] < 1e-12
    for row in f5["rows"]:
        assert row["n_seeds"] == 4
        assert row["n_pair_subadditivity_checks"] == 90
        assert row["n_ssa_checks"] == 195
        assert row["n_araki_lieb_checks"] == 90
        if row["p_mix"] == 0.0:
            assert abs(row["min_ssa"]["mean"]) < 1e-12
            assert all(abs(v["mean"]) < 1e-12 for v in row["pair_mutual_informations"].values())
        else:
            assert row["min_ssa"]["mean"] > 0.0
            assert row["min_pair_mi"]["mean"] > 0.0
            assert all(v["mean"] > 0.0 for v in row["pair_mutual_informations"].values())


def test_t018_experiment_registered_and_claims_evaluated():
    """Validate T-018 claims from verified memory instead of repeating the 100 s ensemble.

    The full fresh T-018 run plus reproducibility-hash check is executed by
    scripts/verify_all.py in the same CI verification sweep, so this test keeps
    the registration, status, evidence, critic-audit, hypothesis and scope
    assertions while avoiding a duplicate slow computation inside pytest.
    """
    assert EXPERIMENTS.get("page_curve_greybody_four_five_party") is run_greybody_four_five_party
    root = Path(__file__).resolve().parents[1]
    stored = json.loads((root / "memory" / "verified_results.json").read_text(encoding="utf-8"))
    claims = {c["id"]: c for c in stored["claims"]}
    assert {"C-PAGE-13", "C-PAGE-14"} <= set(claims)
    engine = VerificationEngine(22)
    critic = CriticAgent(None, {})
    evaluated = []
    for claim_id in ("C-PAGE-13", "C-PAGE-14"):
        old = claims[claim_id]
        fresh_claim = Claim(
            id=old["id"],
            title=old["title"],
            statement=old["statement"],
            assumptions=list(old.get("assumptions", [])),
            scope=old.get("scope", ""),
            task_id=old.get("task_id", ""),
            hypothesis_id=old.get("hypothesis_id", ""),
            notes=old.get("notes", ""),
        )
        claim = engine.evaluate(fresh_claim, [Check.from_dict(e) for e in old.get("evidence", [])])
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
    assert by_id["C-PAGE-13"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-13"].notes
    assert by_id["C-PAGE-14"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-14"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
    for claim in evaluated:
        assert verify_reproducibility(claim) is True
    assert claims["C-PAGE-13"]["hypothesis_id"] == "H-030"
    assert claims["C-PAGE-14"]["hypothesis_id"] == "H-030"
    assert claims["C-PAGE-13"]["task_id"] == "T-018"
    assert claims["C-PAGE-14"]["task_id"] == "T-018"

    hyps = json.loads((root / "hypotheses" / "registry.json").read_text(encoding="utf-8"))
    by_hyp = {h["id"]: h for h in hyps["hypotheses"]}
    assert by_hyp["H-030"]["status"] == "NUMERICALLY_SUPPORTED"
    assert by_hyp["H-030"]["claim_id"] == "C-PAGE-13"
    assert by_hyp["H-030"]["task_id"] == "T-018"

    theory = next((root / "theories").glob("T-018-*.md")).read_text(encoding="utf-8").lower()
    assert "toy model only" in theory
    assert "does not resolve" in theory
    assert "hypothesis" in theory
    assert "p_mix" in theory
    assert "four-party" in theory
    assert "five-party" in theory
    assert "greybody" in theory


def test_t019_conditional_small_ensemble_and_crosscheck():
    seed = pc.COND_SEEDS[0]
    r = pc.simulate_conditional_seed(seed, 6, 2, p_mix=0.5)
    assert r["steps"] == [2, 3, 4]
    assert [row["blocks"] for row in r["rows"]] == [[1, 1], [1, 2], [2, 2]]
    assert r["mixing_steps"] + r["suppressed_steps"] == 6
    assert r["max_unitarity_error"] < 1e-12
    assert r["max_norm_error"] < 1e-12
    for row in r["rows"]:
        assert row["complement_identity_error"] < 1e-10
        assert row["matrix_error"] < 1e-10
        assert row["norm_error"] < 1e-10
        assert row["subadditivity_violation"] < 1e-10
        assert row["i_ab_araki_lieb_violation"] < 1e-10
        assert row["cond_upper_violation"] < 1e-10
        assert row["cond_lower_violation"] < 1e-10
        assert abs(row["s_a_given_b"] - (row["s_ab"] - row["s_b"])) < 1e-10
        assert abs(row["i_ab"] - (row["s_a"] + row["s_b"] - row["s_ab"])) < 1e-10
        assert row["i_ab"] >= -1e-12

    zero = pc.simulate_conditional_seed(seed, 6, 2, p_mix=0.0)
    for row in zero["rows"]:
        assert abs(row["s_a"]) < 1e-12
        assert abs(row["s_b"]) < 1e-12
        assert abs(row["s_ab"]) < 1e-12
        assert abs(row["s_a_given_b"]) < 1e-12
        assert abs(row["i_ab"]) < 1e-12

    dense = pc.simulate_conditional_dense(seed, 6, 2, p_mix=0.5, steps=(4,))
    drow = dense["rows"][0]
    assert drow["blocks"] == [2, 2]
    assert len(drow["s_subsets_dense"]) == 6
    assert drow["max_lanczos_dense_diff"] < 1e-10
    assert drow["complement_identity_error"] < 1e-10
    assert drow["matrix_error"] < 1e-10
    assert drow["subadditivity_violation"] < 1e-10
    assert drow["araki_lieb_violation"] < 1e-10

    x = pc.run_conditional_dense_crosscheck(
        seeds=pc.COND_DENSE_SEEDS[:2], k_values=(4, 5), p_values=pc.COND_P_GRID
    )
    assert len(x["rows"]) == 10
    assert x["max_lanczos_dense_diff"] < 1e-10
    assert x["max_complement_identity_error"] < 1e-10
    assert x["max_matrix_error"] < 1e-10
    assert x["max_subadditivity_violation"] < 1e-10
    assert x["max_araki_lieb_violation"] < 1e-10
    assert x["max_norm_error"] < 1e-12

    a = pc.run_conditional_analysis(
        seeds=pc.COND_SEEDS[:4], k_values=(6,), p_grid=(1.0, 0.0)
    )
    assert a["k_values"] == [6]
    assert a["n_seeds"] == 4
    assert len(a["rows"]) == 6
    assert a["max_complement_identity_error"] < 1e-10
    assert a["max_matrix_error"] < 1e-10
    assert a["max_norm_error"] < 1e-10
    assert a["max_subadditivity_violation"] < 1e-10
    assert a["max_i_ab_araki_lieb_violation"] < 1e-10
    assert a["max_cond_upper_violation"] < 1e-10
    assert a["max_cond_lower_violation"] < 1e-10
    assert a["max_unitarity_error"] < 1e-12
    assert a["max_trajectory_norm_error"] < 1e-12
    for row in a["rows"]:
        if row["p_mix"] == 0.0:
            assert abs(row["s_a"]["mean"]) < 1e-12
            assert abs(row["s_b"]["mean"]) < 1e-12
            assert abs(row["s_ab"]["mean"]) < 1e-12
            assert abs(row["s_a_given_b"]["mean"]) < 1e-12
            assert abs(row["i_ab"]["mean"]) < 1e-12
        else:
            assert row["s_a"]["mean"] > 0.0
            assert row["s_b"]["mean"] > 0.0
            assert row["s_ab"]["mean"] > 0.0
            assert row["i_ab"]["mean"] > 0.0


def test_t019_experiment_registered_and_claims_evaluated():
    """Validate T-019 claims from verified memory instead of repeating the 40 s runner.

    The full fresh T-019 run plus reproducibility-hash check is executed by
    scripts/verify_all.py in the same CI verification sweep, so this test keeps
    the registration, status, evidence, critic-audit, hypothesis and scope
    assertions while avoiding a duplicate slow computation inside pytest.
    The 32-seed signal thresholds and 4-seed rerun subset remain enforced by the
    stored evidence and by the fresh verify_all run.
    """
    assert EXPERIMENTS.get("page_curve_conditional_information_curves") is run_conditional_information_curves
    root = Path(__file__).resolve().parents[1]
    stored = json.loads((root / "memory" / "verified_results.json").read_text(encoding="utf-8"))
    claims = {c["id"]: c for c in stored["claims"]}
    assert {"C-PAGE-15", "C-PAGE-16"} <= set(claims)
    engine = VerificationEngine(23)
    critic = CriticAgent(None, {})
    evaluated = []
    for claim_id in ("C-PAGE-15", "C-PAGE-16"):
        old = claims[claim_id]
        fresh_claim = Claim(
            id=old["id"],
            title=old["title"],
            statement=old["statement"],
            assumptions=list(old.get("assumptions", [])),
            scope=old.get("scope", ""),
            task_id=old.get("task_id", ""),
            hypothesis_id=old.get("hypothesis_id", ""),
            notes=old.get("notes", ""),
        )
        claim = engine.evaluate(fresh_claim, [Check.from_dict(e) for e in old.get("evidence", [])])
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
    assert by_id["C-PAGE-15"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-15"].notes
    assert by_id["C-PAGE-16"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-16"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
    for claim in evaluated:
        assert verify_reproducibility(claim) is True
    assert claims["C-PAGE-15"]["hypothesis_id"] == "H-031"
    assert claims["C-PAGE-16"]["hypothesis_id"] == "H-031"
    assert claims["C-PAGE-15"]["task_id"] == "T-019"
    assert claims["C-PAGE-16"]["task_id"] == "T-019"

    hyps = json.loads((root / "hypotheses" / "registry.json").read_text(encoding="utf-8"))
    by_hyp = {h["id"]: h for h in hyps["hypotheses"]}
    assert by_hyp["H-031"]["status"] == "NUMERICALLY_SUPPORTED"
    assert by_hyp["H-031"]["claim_id"] == "C-PAGE-15"
    assert by_hyp["H-031"]["task_id"] == "T-019"

    theory = next((root / "theories").glob("T-019-*.md")).read_text(encoding="utf-8").lower()
    assert "toy model only" in theory
    assert "does not resolve" in theory
    assert "hypothesis" in theory
    assert "p_mix" in theory
    assert "conditional" in theory
    assert "mutual information" in theory
    assert "greybody" in theory


def test_t020_extended_partition_small_ensemble_and_crosscheck():
    seed = pc.T020_SEEDS[0]
    r = pc.simulate_conditional_seed(seed, 6, 2, p_mix=0.5, partition="interleaved")
    assert r["partition"] == "interleaved"
    assert r["steps"] == [2, 3, 4]
    assert [row["blocks"] for row in r["rows"]] == [[1, 1], [2, 1], [2, 2]]
    assert r["max_unitarity_error"] < 1e-12
    assert r["max_norm_error"] < 1e-12
    for row in r["rows"]:
        assert row["partition"] == "interleaved"
        assert row["complement_identity_error"] < 1e-10
        assert row["matrix_error"] < 1e-10
        assert row["norm_error"] < 1e-10
        assert row["subadditivity_violation"] < 1e-10
        assert row["i_ab_araki_lieb_violation"] < 1e-10
        assert row["cond_upper_violation"] < 1e-10
        assert row["cond_lower_violation"] < 1e-10
        assert row["i_ab"] >= -1e-12

    zero = pc.simulate_conditional_seed(seed, 6, 2, p_mix=0.0, partition="interleaved")
    for row in zero["rows"]:
        assert abs(row["s_a"]) < 1e-12
        assert abs(row["s_b"]) < 1e-12
        assert abs(row["s_ab"]) < 1e-12
        assert abs(row["s_a_given_b"]) < 1e-12
        assert abs(row["i_ab"]) < 1e-12

    dense = pc.simulate_conditional_dense(
        seed, 6, 2, p_mix=0.5, steps=(4,), partition="interleaved"
    )
    drow = dense["rows"][0]
    assert drow["partition"] == "interleaved"
    assert drow["blocks"] == [2, 2]
    assert len(drow["s_subsets_dense"]) == 6
    assert drow["max_lanczos_dense_diff"] < 1e-10
    assert drow["complement_identity_error"] < 1e-10
    assert drow["matrix_error"] < 1e-10

    x = pc.run_conditional_dense_crosscheck(
        seeds=pc.T020_DENSE_SEEDS[:2],
        k_values=(4, 5),
        p_values=pc.T020_P_GRID,
        partition="interleaved",
    )
    assert x["partition"] == "interleaved"
    assert len(x["rows"]) == 10
    assert x["max_lanczos_dense_diff"] < 1e-10
    assert x["max_complement_identity_error"] < 1e-10
    assert x["max_matrix_error"] < 1e-10
    assert x["max_subadditivity_violation"] < 1e-10
    assert x["max_araki_lieb_violation"] < 1e-10
    assert x["max_norm_error"] < 1e-12

    a = pc.run_conditional_analysis(
        seeds=pc.T020_SEEDS[:4], k_values=(6,), p_grid=(1.0, 0.0), partition="interleaved"
    )
    assert a["partition"] == "interleaved"
    assert a["k_values"] == [6]
    assert len(a["rows"]) == 6
    assert a["max_complement_identity_error"] < 1e-10
    assert a["max_matrix_error"] < 1e-10
    assert a["max_norm_error"] < 1e-10
    assert a["max_cond_upper_violation"] < 1e-10
    assert a["max_cond_lower_violation"] < 1e-10
    assert a["max_unitarity_error"] < 1e-12
    for row in a["rows"]:
        assert row["partition"] == "interleaved"
        assert row["n_seeds"] == 4
        if row["p_mix"] == 0.0:
            assert abs(row["s_a"]["mean"]) < 1e-12
            assert abs(row["s_b"]["mean"]) < 1e-12
            assert abs(row["s_ab"]["mean"]) < 1e-12
            assert abs(row["s_a_given_b"]["mean"]) < 1e-12
            assert abs(row["i_ab"]["mean"]) < 1e-12
        else:
            assert row["s_a"]["mean"] > 0.0
            assert row["s_b"]["mean"] > 0.0
            assert row["s_ab"]["mean"] > 0.0
            assert row["i_ab"]["mean"] > 0.0

    assert pc.T020_CONTIG_K == (10, 11, 12)
    assert pc.T020_INTERLEAVED_K == (10, 11)
    assert max(pc.T020_CONTIG_K) >= 12 and 2 ** max(pc.T020_CONTIG_K) > 2048
    assert EXPERIMENTS.get("page_curve_extended_conditional_information_curves") is run_extended_conditional_information_curves


def test_t020_experiment_registered_and_claims_evaluated():
    """Validate T-020 claims from verified memory instead of repeating the 90 s runner.

    The full fresh T-020 run plus reproducibility-hash check is executed by
    scripts/verify_all.py in the same CI verification sweep, so this test keeps
    the registration, status, evidence, critic-audit, hypothesis and scope
    assertions while avoiding a duplicate slow computation inside pytest.
    """
    assert EXPERIMENTS.get("page_curve_extended_conditional_information_curves") is run_extended_conditional_information_curves
    root = Path(__file__).resolve().parents[1]
    stored = json.loads((root / "memory" / "verified_results.json").read_text(encoding="utf-8"))
    claims = {c["id"]: c for c in stored["claims"]}
    assert {"C-PAGE-17", "C-PAGE-18"} <= set(claims)
    engine = VerificationEngine(24)
    critic = CriticAgent(None, {})
    evaluated = []
    for claim_id in ("C-PAGE-17", "C-PAGE-18"):
        old = claims[claim_id]
        fresh_claim = Claim(
            id=old["id"],
            title=old["title"],
            statement=old["statement"],
            assumptions=list(old.get("assumptions", [])),
            scope=old.get("scope", ""),
            task_id=old.get("task_id", ""),
            hypothesis_id=old.get("hypothesis_id", ""),
            notes=old.get("notes", ""),
        )
        claim = engine.evaluate(fresh_claim, [Check.from_dict(e) for e in old.get("evidence", [])])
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
    assert by_id["C-PAGE-17"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-17"].notes
    assert by_id["C-PAGE-18"].status == "NUMERICALLY_SUPPORTED", by_id["C-PAGE-18"].notes
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
    for claim in evaluated:
        assert verify_reproducibility(claim) is True
    assert claims["C-PAGE-17"]["hypothesis_id"] == "H-032"
    assert claims["C-PAGE-18"]["hypothesis_id"] == "H-032"
    assert claims["C-PAGE-17"]["task_id"] == "T-020"
    assert claims["C-PAGE-18"]["task_id"] == "T-020"

    hyps = json.loads((root / "hypotheses" / "registry.json").read_text(encoding="utf-8"))
    by_hyp = {h["id"]: h for h in hyps["hypotheses"]}
    assert by_hyp["H-032"]["status"] == "NUMERICALLY_SUPPORTED"
    assert by_hyp["H-032"]["claim_id"] == "C-PAGE-17"
    assert by_hyp["H-032"]["task_id"] == "T-020"

    theory = next((root / "theories").glob("T-020-*.md")).read_text(encoding="utf-8").lower()
    assert "toy model only" in theory
    assert "does not resolve" in theory
    assert "hypothesis" in theory
    assert "p_mix" in theory
    assert "conditional" in theory
    assert "mutual information" in theory
    assert "interleaved" in theory
    assert "4096" in theory
