"""Tests for the verification engine status rules and formal checks."""
from __future__ import annotations

import pytest
import sympy as sp

from mathematics.status import Check, Claim, Status
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check, z3_checks_for_task
from verification.engine import VerificationEngine, decide_status, summarize_claims, verify_reproducibility
from verification.z3_checks import no_dimensionless_combination, planck_length_unique, planck_time_unique, planck_mass_unique, run_z3_checks


def make_claim(status: str = Status.UNVERIFIED.value) -> Claim:
    return Claim(id="C-TEST-1", title="Test claim", statement="A test statement", status=status, assumptions=["a"], scope="unit test")


def test_formal_plus_independent_check_is_formally_verified():
    status, _ = decide_status(make_claim(), [Check("z3", "z3", True), Check("exact", "exact", True)])
    assert status == "FORMALLY_VERIFIED"


def test_symbolic_plus_exact_is_formally_verified():
    status, _ = decide_status(make_claim(), [Check("sym", "symbolic", True), Check("exact", "exact", True)])
    assert status == "FORMALLY_VERIFIED"


def test_symbolic_plus_interval_is_formally_verified():
    status, _ = decide_status(make_claim(), [Check("sym", "symbolic", True), Check("iv", "interval", True)])
    assert status == "FORMALLY_VERIFIED"


def test_single_check_is_not_enough_for_verified_status():
    status, _ = decide_status(make_claim(), [Check("z3", "z3", True)])
    assert status == "UNVERIFIED"


def test_failed_essential_check_blocks_upgrade():
    status, reason = decide_status(make_claim(), [Check("z3", "z3", True), Check("bad", "exact", False, essential=True)])
    assert status == "UNVERIFIED"
    assert "bad" in reason


def test_refutation_takes_priority():
    status, reason = decide_status(make_claim(), [Check("z3", "z3", True), Check("counter", "exact", True, refutes=True, detail="counterexample")])
    assert status == "REFUTED"
    assert "counter" in reason


def test_numeric_evidence_gives_numerically_supported():
    status, _ = decide_status(make_claim(), [Check("n1", "numeric", True), Check("n2", "property", True)])
    assert status == "NUMERICALLY_SUPPORTED"


def test_hypothesis_without_checks_stays_hypothesis():
    status, _ = decide_status(make_claim(Status.HYPOTHESIS.value), [])
    assert status == "HYPOTHESIS"


def test_engine_attaches_evidence_hash_and_reproducibility():
    claim = make_claim()
    engine = VerificationEngine(cycle=7)
    out = engine.evaluate(claim, [numeric_check("n1", True, "ok"), numeric_check("n2", True, "ok")])
    assert out.status == "NUMERICALLY_SUPPORTED"
    assert out.cycle == 7
    assert len(out.evidence) == 2
    assert out.reproducibility_hash
    assert verify_reproducibility(out) is True
    tampered = Claim.from_dict(out.to_dict())
    tampered.statement = "A different statement"
    assert verify_reproducibility(tampered) is False


def test_reproducibility_hash_tolerates_last_bit_float_jitter():
    a = make_claim()
    a.evidence = [{"name": "n", "kind": "numeric", "passed": True, "data": {"x": 1.234567890123456, "y": 0.0, "zero": 0.0}}]
    b = make_claim()
    b.evidence = [{"name": "n", "kind": "numeric", "passed": True, "data": {"x": 1.234567890123457, "y": -0.0, "zero": 2.220446049250313e-16}}]
    assert a.compute_hash() == b.compute_hash()
    c = make_claim()
    c.evidence = [{"name": "n", "kind": "numeric", "passed": True, "data": {"x": 1.235, "y": 0.0, "zero": 0.0}}]
    assert a.compute_hash() != c.compute_hash()


def test_check_constructors_kinds():
    assert symbolic_check("s", 0).passed is True
    assert symbolic_check("s_bad", 1).passed is False
    assert exact_check("e", True).kind == "exact"
    assert interval_check("i", True).kind == "interval"
    assert numeric_check("n", True).kind == "numeric"
    assert critic_check("c", True).kind == "critic"


def test_check_constructor_evidence_hashes_ignore_last_bit_float_jitter():
    a = make_claim()
    a.evidence = [numeric_check("n", True, detail="fixed detail", data={"x": 1.234567890123456, "tiny": 1e-16}).to_dict()]
    b = make_claim()
    b.evidence = [numeric_check("n", True, detail="fixed detail", data={"x": 1.234567890123457, "tiny": -2e-16}).to_dict()]
    assert a.compute_hash() == b.compute_hash()


def test_symbolic_check_residual_text_is_canonical_for_floats():
    x = sp.Symbol("x")
    exact = symbolic_check("s_exact", (x + 1) ** 2 - x**2 - 2 * x - 1)
    assert exact.passed is True
    assert exact.data["residual"] == "0"
    a = symbolic_check("s_float", sp.Float("1.0000000000000001e-16"))
    b = symbolic_check("s_float", sp.Float("1.0000000000000002e-16"))
    assert a.passed is False and b.passed is False
    assert a.data["residual"] == b.data["residual"] == "1e-16"
    assert a.detail == b.detail == "nonzero residual: 1e-16"


def test_z3_proofs_pass():
    for check in (planck_length_unique(), planck_time_unique(), planck_mass_unique()):
        assert check.kind == "z3"
        assert check.passed is True, check.detail
        assert check.data.get("solver_unique") == "unsat"
    ndc = no_dimensionless_combination()
    assert ndc.passed is True
    assert ndc.data.get("no_nontrivial_solution") == "True"
    assert ndc.data.get("trivial_solution_exists") == "True"
    assert len(run_z3_checks()) == 4
    assert len(z3_checks_for_task("T-001")) == 4
    assert z3_checks_for_task("T-003") == []


def test_summarize_claims_counts():
    counts = summarize_claims([{"status": "REFUTED"}, {"status": "REFUTED"}, {"status": "FORMALLY_VERIFIED"}])
    assert counts == {"REFUTED": 2, "FORMALLY_VERIFIED": 1}
