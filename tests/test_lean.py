"""Tests for the Lean 4 bridge (compile test skips if Lean is not installed)."""
from __future__ import annotations

import json
import subprocess
import sys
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


def test_verify_lean_cli_reports_malformed_manifest_and_symlink_report(tmp_path):
    root = tmp_path / "repo"
    (root / "proofs" / "lean").mkdir(parents=True)
    (root / "proofs" / "lean" / "manifest.json").write_bytes(b"\xff\xfe")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_lean.py"), "--root", str(root), "--report", str(tmp_path / "report.json")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False
    assert payload.get("errors") or payload.get("error")

    good_root = tmp_path / "good"
    (good_root / "proofs" / "lean").mkdir(parents=True)
    (good_root / "proofs" / "lean" / "manifest.json").write_text(json.dumps({"files": []}), encoding="utf-8")
    target = tmp_path / "target.json"
    target.write_text("keep", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_lean.py"), "--root", str(good_root), "--report", str(link)],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False and "symlink" in payload["error"]
    assert target.read_text(encoding="utf-8") == "keep"

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_lean.py"), "--root", str(tmp_path / "missing")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False and "directory" in payload["error"]
