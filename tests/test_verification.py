"""Tests for the verification engine status rules and formal checks."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import sympy as sp

from mathematics.status import Check, Claim, Status, sha256_of, stable_for_hash
from simulations.lqc_numeric import is_unimodal_minimum, solve_bounce
from verification.checks import critic_check, exact_check, interval_check, numeric_check, symbolic_check, z3_checks_for_task
from verification.engine import VerificationEngine, VerificationError, decide_status, evidence_fingerprint, summarize_claims, verify_reproducibility
from verification.lean import check_lean_file, verify_lean_proofs
from verification.z3_checks import no_dimensionless_combination, planck_length_unique, planck_time_unique, planck_mass_unique, run_z3_checks

ROOT = Path(__file__).resolve().parents[1]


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


def test_stable_for_hash_boundaries_and_nested_containers():
    assert stable_for_hash(1.23456789) == 1.23457
    assert stable_for_hash(1e-14) == 0.0
    assert stable_for_hash(-1e-14) == 0.0
    assert stable_for_hash({"x": [1e-15, -0.0], "y": {"z": 2e-13}}) == {"x": [0.0, 0.0], "y": {"z": 2e-13}}
    assert stable_for_hash(float("nan")) == "nan"
    assert stable_for_hash(float("inf")) == "inf"


def test_reproducibility_hash_exposes_non_canonical_edge_cases():
    base = make_claim()
    base.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}]},
    }]
    noisy = make_claim()
    noisy.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.6703452750000001, "error": 1.9984014443252818e-15}]},
    }]
    assert base.compute_hash() == noisy.compute_hash()
    # Integer histograms and raw float text are not normalised: they are known
    # cross-platform hash hazards, so T-018 must keep them out of evidence.
    changed_count = make_claim()
    changed_count.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:62, 6:2; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}]},
    }]
    assert base.compute_hash() != changed_count.compute_hash()
    changed_text = make_claim()
    changed_text.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}], "raw": [0.017651805159658474]},
    }]
    raw_variant = make_claim()
    raw_variant.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}], "raw": [0.017651805159658362]},
    }]
    # Listed raw floats are rounded by stable_for_hash; raw numbers in text are not.
    assert changed_text.compute_hash() == raw_variant.compute_hash()
    text_variant = make_claim()
    text_variant.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}], "raw_text": "0.017651805159658474"},
    }]
    text_variant2 = make_claim()
    text_variant2.evidence = [{
        "name": "n",
        "kind": "numeric",
        "passed": True,
        "detail": "counts: 5:61, 6:3; residual 0.0177",
        "data": {"rows": [{"mean": 0.670345275, "error": 1.5543122344752192e-15}], "raw_text": "0.017651805159658362"},
    }]
    assert text_variant.compute_hash() != text_variant2.compute_hash()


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


def test_engine_rejects_unsupported_check_type_and_malformed_dict():
    engine = VerificationEngine()
    with pytest.raises(VerificationError, match="unsupported check type"):
        engine.evaluate(make_claim(), ["not a check"])
    with pytest.raises(VerificationError, match="invalid check dict"):
        engine.evaluate(make_claim(), [{"kind": "numeric", "passed": True}])


def test_verify_reproducibility_rejects_blank_hash_and_fingerprint_is_jitter_stable():
    claim = make_claim()
    claim.evidence = [numeric_check("n", True, detail="ok", data={"x": 1.234567890123456}).to_dict()]
    claim.finalize()
    assert verify_reproducibility(claim) is True
    claim.reproducibility_hash = ""
    assert verify_reproducibility(claim) is False
    a = {"statement": "s", "assumptions": ["a"], "evidence": [{"x": 1.234567890123456, "tiny": 1e-16}]}
    b = {"statement": "s", "assumptions": ["a"], "evidence": [{"x": 1.234567890123457, "tiny": -2e-16}]}
    assert evidence_fingerprint(a) == evidence_fingerprint(b)
    assert evidence_fingerprint(a) != evidence_fingerprint(dict(a, statement="other"))


def test_stable_for_hash_boundaries_are_clean_and_canonical():
    assert stable_for_hash(0.0) == 0.0
    assert stable_for_hash(-0.0) == 0.0
    assert stable_for_hash(9.999999e-14) == 0.0
    assert stable_for_hash(-9.999999e-14) == 0.0
    assert stable_for_hash(1e-13) == 1e-13
    assert stable_for_hash(float("nan")) == "nan"
    assert stable_for_hash(float("inf")) == "inf"
    assert stable_for_hash(float("-inf")) == "-inf"
    assert sha256_of({"b": [1, 2], "a": {"y": 2, "x": 1}}) == sha256_of({"a": {"x": 1, "y": 2}, "b": (1, 2)})


def test_decision_boundaries_require_passed_and_essential_checks():
    status, reason = decide_status(make_claim(), [Check("soft", "exact", False, essential=False)])
    assert status == "UNVERIFIED" and reason == "no passing evidence"
    status, reason = decide_status(make_claim(), [Check("unpassed_refutation", "exact", False, refutes=True)])
    assert status == "UNVERIFIED" and "essential" in reason
    status, reason = decide_status(make_claim(), [Check("only_formal", "z3", True)])
    assert status == "UNVERIFIED" and "insufficient" in reason


def test_engine_evaluate_is_deterministic_modulo_timestamp():
    checks = [numeric_check("n1", True, "ok", {"x": 1.0}), numeric_check("n2", True, "ok", {"y": 2.0})]
    a = VerificationEngine(cycle=3).evaluate(make_claim(), checks)
    b = VerificationEngine(cycle=3).evaluate(make_claim(), checks)
    assert a.reproducibility_hash == b.reproducibility_hash
    assert a.status == b.status and a.notes == b.notes


def test_check_lean_file_error_paths(tmp_path):
    missing = check_lean_file(tmp_path / "missing.lean", lean_bin="lean")
    assert missing["passed"] is False and missing["detail"] == "file missing"
    bad_path = tmp_path / "Bad.lean"
    bad_path.write_text("theorem t : True := by sorry\n", encoding="utf-8")
    bad = check_lean_file(bad_path, lean_bin=None)
    assert bad["passed"] is False
    assert bad["forbidden_tokens"] == ["sorry"]
    clean_path = tmp_path / "Clean.lean"
    clean_path.write_text("theorem t : True := trivial\n", encoding="utf-8")
    no_bin = check_lean_file(clean_path, lean_bin=None)
    assert no_bin["passed"] is False and no_bin["available"] is False
    assert no_bin["detail"] == "Lean binary not found"


def test_verify_lean_proofs_handles_bad_manifest_and_comment_only_theorems(tmp_path):
    lean_dir = tmp_path / "proofs" / "lean"
    lean_dir.mkdir(parents=True)
    (lean_dir / "manifest.json").write_text("{not json", encoding="utf-8")
    bad = verify_lean_proofs(tmp_path, run=False)
    assert bad["passed"] is False
    assert any("manifest" in e for e in bad["errors"])
    proof = lean_dir / "Proof.lean"
    proof.write_text("-- theorem ghost : True := trivial\ntheorem real : True := trivial\n", encoding="utf-8")
    (lean_dir / "manifest.json").write_text(
        json.dumps({"files": [{"path": "proofs/lean/Proof.lean", "theorems": ["real", "ghost"]}]}),
        encoding="utf-8",
    )
    res = verify_lean_proofs(tmp_path, run=False)
    assert res["passed"] is False
    entry = res["files"][0]
    assert entry["theorems_present"] == {"real": True, "ghost": False}
    assert "ghost" in entry["detail"]


def test_verify_lean_proofs_skip_mode_rejects_forbidden_token(tmp_path):
    lean_dir = tmp_path / "proofs" / "lean"
    lean_dir.mkdir(parents=True)
    proof = lean_dir / "Proof.lean"
    proof.write_text("theorem bad : True := by sorry\n", encoding="utf-8")
    (lean_dir / "manifest.json").write_text(
        json.dumps({"files": [{"path": "proofs/lean/Proof.lean", "theorems": ["bad"]}]}),
        encoding="utf-8",
    )
    res = verify_lean_proofs(tmp_path, run=False)
    assert res["passed"] is False
    assert res["files"][0]["passed"] is False
    assert res["files"][0]["forbidden_tokens"] == ["sorry"]


def test_verify_lean_cli_writes_json_error_report(tmp_path):
    (tmp_path / "proofs" / "lean").mkdir(parents=True)
    (tmp_path / "proofs" / "lean" / "manifest.json").write_text("{not json", encoding="utf-8")
    report = tmp_path / "report.json"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_lean.py"), "--root", str(tmp_path), "--report", str(report)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False
    report_data = json.loads(report.read_text(encoding="utf-8"))
    assert report_data["passed"] is False
    assert any("manifest" in e for e in report_data["errors"])


def test_lqc_unimodal_check_uses_actual_minimum_and_tolerates_jitter():
    assert is_unimodal_minimum([3.0, 2.0, 1.0, 2.0, 3.0]) is True
    assert is_unimodal_minimum([5.0, 4.0, 3.0, 2.0, 1.0, 2.0, 3.0, 4.0]) is True
    assert is_unimodal_minimum([1.0, 1.0 - 1e-15, 1.0, 1.0 + 1e-15]) is True
    assert is_unimodal_minimum([1.0, 2.0, 1.5, 3.0]) is False


def test_lqc_numeric_result_is_deterministic_and_hash_stable():
    fine = solve_bounce(tau_max=5.0, n_points=401, rtol=1e-11, atol=1e-13)
    assert fine["bounce_located"] is True
    assert fine["rho_bounded_by_rho_c"] is True
    assert fine["x_unimodal_minimum"] is True
    assert fine["H_sign_change"] is True
    assert fine["gr_limit_ok"] is True
    assert fine["max_relative_error_vs_analytic"] < 1e-6
    assert fine["max_H_error_difference"] < 1e-8
    assert fine["quadrature_abs_error"] < 1e-8
    again = solve_bounce(tau_max=5.0, n_points=401, rtol=1e-11, atol=1e-13)
    keys = ("max_relative_error_vs_analytic", "max_H_error_difference", "quadrature_abs_error", "x_min_numerical", "rho_max_over_rho_c")
    assert all(fine[k] == again[k] for k in keys)
    data = {
        k: fine[k]
        for k in ("x_min_numerical", "rho_max_over_rho_c", "H_before_bounce", "H_after_bounce", "H_sign_change", "x_unimodal_minimum")
    }
    jitter = dict(data)
    jitter["H_before_bounce"] = data["H_before_bounce"] * (1.0 + 1e-15)
    jitter["H_after_bounce"] = data["H_after_bounce"] * (1.0 + 1e-15)
    jitter["rho_max_over_rho_c"] = data["rho_max_over_rho_c"] + 1e-15
    assert sha256_of(data) == sha256_of(jitter)
