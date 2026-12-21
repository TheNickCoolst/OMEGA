"""Tests for T-008: spectral dimension of 2D Poisson causal sets."""
from __future__ import annotations

import numpy as np
import pytest

from agents.critic import CriticAgent
from experiments.exp_causal_set import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from simulations import causal_set as cs
from verification.engine import VerificationEngine


def _brute_force_hasse(C: np.ndarray) -> np.ndarray:
    N = C.shape[0]
    A = np.zeros((N, N), dtype=bool)
    for i in range(N):
        for j in range(i + 1, N):
            if C[i, j] and not np.any(C[i, :] & C[:, j]):
                A[i, j] = A[j, i] = True
            elif C[j, i] and not np.any(C[j, :] & C[:, i]):
                A[i, j] = A[j, i] = True
    return A


def test_sprinkling_diamond_and_causal_order():
    N = 80
    sp = cs.sprinkle_2d_diamond(N, 1234)
    u, v, t, x = sp["u"], sp["v"], sp["t"], sp["x"]
    assert sp["volume"] == 0.5 and sp["density"] == 2 * N
    assert np.all((u >= 0) & (u <= 1)) and np.all((v >= 0) & (v <= 1))
    assert np.all(t >= 0) and np.all(t <= 1)
    assert np.all(np.abs(x) <= np.minimum(t, 1 - t) + 1e-12)
    C_uv = cs.causal_matrix_from_lightcone(u, v)
    C_tx = cs.causal_matrix_from_tx(t, x)
    assert np.array_equal(C_uv, C_tx)
    assert not np.any(np.diag(C_uv))
    assert not np.any(C_uv & C_uv.T)
    # transitivity: i<j and j<k implies i<k
    prod = C_uv.astype(int) @ C_uv.astype(int)
    assert np.all((prod > 0) <= C_uv)


def test_comparability_and_hasse_graphs_match_definition():
    sp = cs.sprinkle_2d_diamond(40, 99)
    C = cs.causal_matrix_from_lightcone(sp["u"], sp["v"])
    A_comp = cs.comparability_adjacency(C)
    A_hasse = cs.hasse_adjacency(C)
    assert np.array_equal(A_comp, A_comp.T)
    assert np.array_equal(A_hasse, A_hasse.T)
    assert np.all(np.diag(A_comp) == 0) and np.all(np.diag(A_hasse) == 0)
    assert np.all(A_hasse <= A_comp)
    assert np.allclose(A_comp, (C | C.T).astype(float))
    assert np.array_equal(A_hasse.astype(bool), _brute_force_hasse(C))
    # every cover relation is causal and has no intermediate element
    rows, cols = np.nonzero(np.triu(A_hasse))
    assert len(rows) > 0
    for i, j in zip(rows, cols):
        if C[i, j]:
            assert not np.any(C[i, :] & C[:, j])
        else:
            assert C[j, i]
            assert not np.any(C[j, :] & C[:, i])


def test_normalized_laplacian_spectrum_bounds():
    sp = cs.sprinkle_2d_diamond(120, 7)
    C = cs.causal_matrix_from_lightcone(sp["u"], sp["v"])
    for A in (cs.comparability_adjacency(C), cs.hasse_adjacency(C)):
        ev = cs.laplacian_eigenvalues(A)
        assert ev[0] < 1e-9
        assert np.sum(ev < 1e-9) == 1  # connected graph
        assert ev[-1] <= 2.0 + 1e-8
        assert np.all(np.diff(ev) >= -1e-8)
        P = cs.return_probability(ev, np.array([0.1, 1.0, 10.0]))
        assert np.all((P > 0) & (P <= 1.0))
        assert P[0] > P[1] > P[2]


def test_plateau_metrics_distinguish_plateau_from_crossing():
    sig = np.geomspace(0.05, 100.0, 160)
    flat = np.full_like(sig, 2.0)
    res = cs.plateau_metrics(flat, sig)
    assert res["stable_plateau"] is True
    assert res["max_factor"] >= 3.0
    assert res["max_points"] == len(sig)
    rising = 2.0 * np.log10(sig / sig[0]) + 1.0
    res2 = cs.plateau_metrics(rising, sig)
    assert res2["stable_plateau"] is False
    res3 = cs.plateau_metrics(np.full_like(sig, 4.0), sig)
    assert res3["stable_plateau"] is False
    single = np.full_like(sig, 5.0)
    single[10] = 2.0
    res4 = cs.plateau_metrics(single, sig)
    assert res4["max_points"] == 1 and res4["max_factor"] == 1.0
    assert res4["stable_plateau"] is False


def test_lanczos_heat_trace_agrees_with_dense_small_graph():
    N = 150
    sp = cs.sprinkle_2d_diamond(N, 20261218)
    C = cs.causal_matrix_from_lightcone(sp["u"], sp["v"])
    A = cs.comparability_adjacency(C)
    ev = cs.laplacian_eigenvalues(A)
    sig = cs.SIGMA_GRID
    P_exact = cs.return_probability(ev, sig)
    P_slq = cs.lanczos_heat_trace(cs.normalized_laplacian(A), sig, probes=12, steps=45, seed=5)
    mask = (sig >= 0.3) & (sig <= 10.0)
    rel = np.abs(P_slq[mask] - P_exact[mask]) / P_exact[mask]
    assert rel.mean() < 0.01
    ds_exact = cs.local_spectral_dimension(ev, sig)
    ds_slq = -2.0 * np.gradient(np.log(P_slq), np.log(sig))
    assert abs(ds_slq.max() - ds_exact.max()) < 0.2
    assert abs(sig[ds_slq.argmax()] - sig[ds_exact.argmax()]) < 1.0


def test_stable_peak_index_is_invariant_to_last_bit_ties():
    base = np.array([0.0, 2.0, 2.0, 0.0])
    plus = np.array([0.0, 2.0 + 1e-15, 2.0, 0.0])
    minus = np.array([0.0, 2.0, 2.0 - 1e-15, 0.0])
    idx = cs.stable_peak_index(base)
    assert cs.stable_peak_index(plus) == idx
    assert cs.stable_peak_index(minus) == idx
    assert idx == 2
    plateau = np.array([0.0, 2.0, 2.0, 2.0, 0.0])
    jittered = plateau.copy()
    jittered[1] += 1e-15
    jittered[3] -= 1e-15
    assert cs.stable_peak_index(plateau) == cs.stable_peak_index(jittered) == 2
    unique = np.array([0.0, 1.0, 3.0, 2.0, 0.0])
    assert cs.stable_peak_index(unique) == 2


def test_plateau_metrics_boundary_is_last_bit_stable():
    sig = np.geomspace(0.05, 100.0, 160)
    ds = np.full_like(sig, 3.0)
    ds[20:81] = 2.0
    ds[20] = 2.0 + cs.PLATEAU_TOL + 5e-13
    base = cs.plateau_metrics(ds, sig)
    for delta in (-1e-15, 1e-15):
        changed = ds.copy()
        changed[20] += delta
        changed[80] -= delta
        assert cs.plateau_metrics(changed, sig) == base
    ds[20] = 3.0
    factor = float(sig[80] / sig[21])
    stable = cs.plateau_metrics(ds, sig, min_factor=factor + 5e-13)
    jittered = ds.copy()
    jittered[21:81] += 1e-15
    assert stable["stable_plateau"] == cs.plateau_metrics(jittered, sig, min_factor=factor + 5e-13)["stable_plateau"]


def test_analyze_eigenvalues_uses_stable_peak_index():
    sp = cs.sprinkle_2d_diamond(80, 20261218)
    C = cs.causal_matrix_from_lightcone(sp["u"], sp["v"])
    ev = cs.laplacian_eigenvalues(cs.comparability_adjacency(C))
    summary = cs.analyze_eigenvalues(ev)
    idx = cs.stable_peak_index(summary["ds_curve"])
    assert summary["peak_sigma"] == float(cs.SIGMA_GRID[idx])
    assert summary["peak_ds"] == float(summary["ds_curve"][idx])


def test_causal_set_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("causal_set") is run
    out = run({"id": "T-008"}, {"cycle": 9})
    assert {item["claim"].id for item in out["claims"]} == {"C-CAUSAL-1", "C-CAUSAL-2"}
    engine = VerificationEngine(9)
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
    assert by_id["C-CAUSAL-1"].status == "NUMERICALLY_SUPPORTED", by_id["C-CAUSAL-1"].notes
    assert by_id["C-CAUSAL-1"].hypothesis_id == "H-010"
    assert by_id["C-CAUSAL-2"].status == "REFUTED", by_id["C-CAUSAL-2"].notes
    assert any(e["kind"] == "numeric" for e in by_id["C-CAUSAL-2"].evidence)
    hyp = out["hypotheses"][0]
    assert hyp["id"] == "H-010" and hyp["claim_id"] == "C-CAUSAL-2"
    assert out["failed_approaches"][0]["id"] == "F-002"
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]


def test_sprinkle_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="N must be at least 2"):
        cs.sprinkle_2d_diamond(1, 1)
    with pytest.raises(ValueError, match="integer"):
        cs.sprinkle_2d_diamond(10.5, 1)
    with pytest.raises(ValueError, match="integer"):
        cs.sprinkle_2d_diamond(True, 1)
    with pytest.raises(ValueError, match="seed"):
        cs.sprinkle_2d_diamond(10, "bad")
    with pytest.raises(ValueError, match="seed"):
        cs.sprinkle_2d_diamond(10, True)
    with pytest.raises(ValueError, match="seed"):
        cs.sprinkle_2d_diamond(10, -1)


def test_causal_helpers_reject_malformed_arrays_and_matrices():
    with pytest.raises(ValueError, match="1D"):
        cs.causal_matrix_from_lightcone([[0.1]], [0.2])
    with pytest.raises(ValueError, match="same length"):
        cs.causal_matrix_from_lightcone([0.1, 0.2], [0.3])
    with pytest.raises(ValueError, match="finite"):
        cs.causal_matrix_from_tx([0.0, np.nan], [0.0, 0.0])
    with pytest.raises(ValueError, match="square"):
        cs.comparability_adjacency([1, 2])
    with pytest.raises(ValueError, match="square"):
        cs.hasse_adjacency(np.zeros((2, 3)))
    with pytest.raises(ValueError, match="square"):
        cs.normalized_laplacian(np.array([]))
    with pytest.raises(ValueError, match="finite"):
        cs.normalized_laplacian([[0, np.inf], [np.inf, 0]])
    with pytest.raises(ValueError, match="square"):
        cs.laplacian_eigenvalues([[0, 1, 2], [1, 0, 3]])


def test_probability_and_spectral_helpers_reject_degenerate_inputs():
    with pytest.raises(ValueError, match="empty"):
        cs.return_probability([], [1.0])
    with pytest.raises(ValueError, match="non-negative"):
        cs.return_probability([0.0, 1.0], [-1.0])
    ev = np.array([0.0, 1.0])
    with pytest.raises(ValueError, match="at least 2 sigma"):
        cs.local_spectral_dimension(ev, [1.0])
    with pytest.raises(ValueError, match="increasing"):
        cs.local_spectral_dimension(ev, [2.0, 1.0])
    with pytest.raises(ValueError, match="positive"):
        cs.plateau_metrics([2.0, 2.0], [-1.0, 1.0])
    with pytest.raises(ValueError, match="same length"):
        cs.plateau_metrics([2.0, 2.0], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError, match="empty"):
        cs.stable_peak_index([])
    with pytest.raises(ValueError, match="finite"):
        cs.stable_peak_index([np.nan, np.inf])
    with pytest.raises(ValueError, match="probes"):
        cs.lanczos_heat_trace(np.eye(2), [1.0], probes=0)
    with pytest.raises(ValueError, match="steps"):
        cs.lanczos_heat_trace(np.eye(2), [1.0], steps=0)
    with pytest.raises(ValueError, match="square"):
        cs.lanczos_heat_trace([1.0, 2.0], [1.0])
    with pytest.raises(ValueError, match="at least 2"):
        cs._er_matched_adjacency(np.zeros((1, 1)), 1)
