"""Tests for T-009: entanglement first law in a finite-dimensional toy model."""
from __future__ import annotations

import numpy as np
import sympy as sp

from agents.critic import CriticAgent
from experiments.exp_entanglement import run
from experiments.registry import EXPERIMENTS
from mathematics.status import Check
from physics import entanglement_first_law as efl
from verification.engine import VerificationEngine


def test_thermal_state_and_partial_trace_properties():
    # Bell state |Phi+> has maximally mixed reduced state.
    phi = np.zeros(4)
    phi[0] = phi[3] = 1.0 / np.sqrt(2.0)
    rho = np.outer(phi, phi)
    rho_a = efl.partial_trace(rho, 2, 2)
    assert np.allclose(rho_a, np.eye(2) / 2.0, atol=1e-12)

    # Product state |0>_A |0>_B is pure on A.
    prod = np.zeros((2, 3))
    prod[0, 0] = 1.0
    rho_prod = np.outer(prod.reshape(-1), prod.reshape(-1).conj())
    rho_a3 = efl.partial_trace(rho_prod, 2, 3)
    assert np.allclose(rho_a3, np.diag([1.0, 0.0]), atol=1e-12)

    # Diagonal thermal state at beta = ln 2 matches exact rational weights.
    for dims in ((2, 2), (2, 3)):
        da, db = dims
        d = da * db
        h = np.diag(np.arange(d, dtype=float))
        st = efl.thermal_state(h, np.log(2.0))
        z, p, rho_a_diag = efl.rational_thermal_diagonal(dims)
        expected = np.array([float(x) for x in p])
        assert np.allclose(np.diag(st), expected, atol=1e-12)
        assert abs(np.trace(st).real - 1.0) < 1e-12
        assert np.linalg.eigvalsh(st).min() > 0.0
        ra = efl.partial_trace(st, da, db)
        assert np.allclose(np.diag(ra), [float(x) for x in rho_a_diag], atol=1e-12)
        assert sp.simplify(sp.Add(*p) - 1) == 0


def test_modular_hamiltonian_and_relative_entropy_identity():
    rng = np.random.default_rng(7)
    a = rng.normal(size=(3, 3)) + 1j * rng.normal(size=(3, 3))
    rho = a @ a.conj().T
    rho = rho / np.trace(rho)
    k = efl.modular_hamiltonian(rho)
    # exp(-K) = rho
    ev, vec = np.linalg.eigh(rho)
    exp_neg_k = (vec * np.exp(-np.diag(vec.conj().T @ k @ vec))) @ vec.conj().T
    assert np.allclose(exp_neg_k, rho, atol=1e-10)

    sigma = 0.7 * rho + 0.3 * np.eye(3) / 3.0
    assert efl.relative_entropy(rho, rho) < 1e-12
    assert efl.relative_entropy(sigma, rho) > 0.0

    # Delta S - Delta <K> = -S(sigma||rho) for a full-rank reference rho.
    s_ref = efl.von_neumann_entropy(rho)
    s_new = efl.von_neumann_entropy(sigma)
    dk = efl.expectation(k, sigma) - efl.expectation(k, rho)
    remainder = (s_new - s_ref) - dk
    assert abs(remainder + efl.relative_entropy(sigma, rho)) < 1e-10
    assert remainder <= 1e-12


def test_exact_symbolic_and_rational_identities():
    assert efl.symbolic_remainder_identity() == 0
    assert efl.symbolic_thermal_first_law_2x2() == 0
    z22, p22, ra22 = efl.rational_thermal_diagonal((2, 2))
    z23, p23, ra23 = efl.rational_thermal_diagonal((2, 3))
    assert z22 == sp.Rational(15, 8) and z23 == sp.Rational(63, 32)
    assert [sp.simplify(x) for x in ra22] == [sp.Rational(4, 5), sp.Rational(1, 5)]
    assert [sp.simplify(x) for x in ra23] == [sp.Rational(8, 9), sp.Rational(1, 9)]


def test_small_perturbation_quadratic_scaling_and_failure_map():
    analysis = efl.run_analysis()
    curves = analysis["curves"]
    assert len(curves) == 6
    for curve in curves:
        assert curve["derivative_mismatch"] < 1e-4
        assert 1.8 <= curve["exponent"] <= 2.2
        assert curve["max_identity_error"] < 1e-10
        assert curve["remainder_sign_ok"] is True
        assert curve["eps_fail"] is not None
        assert curve["rel_dev_at_eps_1"] is not None and curve["rel_dev_at_eps_1"] >= 0.10
    # Hamiltonian family uses a wider scan range than affine mixing.
    ham = next(c for c in curves if c["family"] == "hamiltonian")
    aff = next(c for c in curves if c["family"] == "affine")
    assert max(ham["eps_scan"]) > 1.0 and max(aff["eps_scan"]) == 1.0


def test_entanglement_experiment_registered_and_claims_evaluated():
    assert EXPERIMENTS.get("entanglement") is run
    out = run({"id": "T-009"}, {"cycle": 11})
    assert {item["claim"].id for item in out["claims"]} == {"C-ENT-1", "C-ENT-2", "C-ENT-3"}
    engine = VerificationEngine(11)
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
    assert by_id["C-ENT-1"].status == "NUMERICALLY_SUPPORTED", by_id["C-ENT-1"].notes
    assert by_id["C-ENT-2"].status == "NUMERICALLY_SUPPORTED", by_id["C-ENT-2"].notes
    assert by_id["C-ENT-3"].status == "FORMALLY_VERIFIED", by_id["C-ENT-3"].notes
    assert by_id["C-ENT-1"].hypothesis_id == "H-011"
    assert out["hypotheses"][0]["id"] == "H-011"
    assert out["hypotheses"][0]["claim_id"] == "C-ENT-1"
    assert all(e["passed"] for c in evaluated for e in c.evidence), [
        (c.id, e["name"]) for c in evaluated for e in c.evidence if not e["passed"]
    ]
