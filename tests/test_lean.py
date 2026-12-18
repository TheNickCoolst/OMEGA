"""Tests for the Lean 4 bridge (compile test skips if Lean is not installed)."""
from __future__ import annotations

from pathlib import Path

import pytest

from verification.lean import FORBIDDEN_TOKENS, scan_source, strip_lean_comments, verify_lean_proofs

ROOT = Path(__file__).resolve().parents[1]


def test_forbidden_tokens_are_detected():
    assert scan_source("theorem t : True := by sorry") == ["sorry"]
    assert set(scan_source("axiom bad : False\nunsafe def x := 1")) == {"axiom", "unsafe"}
    assert scan_source("theorem ok (a : Int) : a = a := rfl") == []
    assert scan_source("-- sorry in a comment\n/- axiom in block -/\ntheorem ok : True := trivial") == []
    assert strip_lean_comments("a -- sorry\nb") .strip() == "a\nb" or "sorry" not in strip_lean_comments("a -- sorry\nb")


def test_lean_proofs_compile_or_skip():
    result = verify_lean_proofs(ROOT, run=True)
    if not result["available"]:
        pytest.skip("Lean toolchain not installed in this environment")
    assert result["passed"] is True, result
    assert result["files"][0]["theorems_present"]
    assert all(result["files"][0]["theorems_present"].values())


def test_skip_mode_still_checks_forbidden_tokens():
    result = verify_lean_proofs(ROOT, run=False)
    assert result["passed"] is True
    assert all(f["passed"] for f in result["files"])
    assert all(f["theorems_present"].values() for f in result["files"])
