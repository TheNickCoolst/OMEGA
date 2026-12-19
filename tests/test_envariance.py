"""Tests for T-010: envariance and the Born rule in a finite-dimensional toy model."""
from __future__ import annotations

import numpy as np

from agents.critic import CriticAgent
from experiments.exp_envariance import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from physics import envariance as env
from verification.engine import VerificationEngine


def test_equal_amplitude_envariance_and_reduced_state():
    amps, psi = env.equal_amplitude_state(2, (0.0, 0.9))
    u_s = env.swap_system_unitary(2, 0, 1)
    a = amps[1] / amps[0]
    b = amps[0] / amps[1]
    u_e = env.swap_environment_unitary(2, 0, 1, a, b)
    assert env.swap_is_unitary(u_s) and env.swap_is_unitary(u_e)
    assert np.allclose(u_e @ u_s @ psi, psi, atol=1e-12)
    rho_s = env.partial_trace_env(psi, 2)
    u_s_red = env.swap_system_reduced(2, 0, 1)
    assert np.allclose(rho_s, np.eye(2) / 2.0, atol=1e-12)
    assert np.allclose(u_s_red @ rho_s @ u_s_red.conj().T, rho_s, atol=1e-12)

    # Unequal amplitudes: reduced state changes under the swap.
    unequal = np.array([0.6, 0.8])
    psi_u = env.state_vector(unequal)
    rho_u = env.partial_trace_env(psi_u, 2)
    assert np.allclose(rho_u, np.diag([0.36, 0.64]), atol=1e-12)
    swapped = u_s_red @ rho_u @ u_s_red.conj().T
    assert np.linalg.norm(swapped - rho_u) > 0.1


def test_symbolic_and_exact_checks():
    assert env.symbolic_equal_amplitude_envariance() == 0
    assert env.symbolic_swap_linear_solution() == 0
    assert env.symbolic_unequal_unitarity_condition() == 0
    assert env.symbolic_reduced_state_swap_condition() == 0
    assert env.symbolic_counting_born_weights() == 0
    assert env.exact_rational_swap_and_reduced_states() is True
    assert env.exact_rational_counting_born_weights() is True


def test_numeric_analysis_metrics():
    analysis = env.run_analysis()
    assert analysis["equal_env_error"] < 1e-12
    assert analysis["equal_reduced_error"] < 1e-12
    assert analysis["equal_trace_error"] < 1e-12
    assert analysis["phase_error"] < 1e-12
    assert analysis["unitary_ok"] is True
    assert analysis["equal_pairs"] == 10  # 1 + 3 + 6 swaps for n=2,3,4
    assert analysis["unequal_min_defect"] > 0.05
    assert analysis["counting_error"] < 1e-12
    assert analysis["counting_sum_error"] < 1e-12
    assert analysis["alternative_deviation"] > 0.05


def test_envariance_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("envariance") is run
    out = run({"id": "T-010"}, {"cycle": 13})
    assert {item["claim"].id for item in out["claims"]} == {"C-ENV-1", "C-ENV-2", "C-ENV-3"}
    engine = VerificationEngine(13)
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
    assert by_id["C-ENV-1"].status == "FORMALLY_VERIFIED", by_id["C-ENV-1"].notes
    assert by_id["C-ENV-2"].status == "FORMALLY_VERIFIED", by_id["C-ENV-2"].notes
    assert by_id["C-ENV-3"].status == "NUMERICALLY_SUPPORTED", by_id["C-ENV-3"].notes
    assert len(out["hypotheses"]) == 1
    assert out["hypotheses"][0]["id"] == "H-012"
    assert out["hypotheses"][0]["claim_id"] is None
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
