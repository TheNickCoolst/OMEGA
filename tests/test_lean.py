"""Tests for the Lean 4 bridge (compile test skips if Lean is not installed)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from verification.lean import (
    check_lean_file,
    scan_source,
    strip_lean_comments,
    verify_lean_proofs,
)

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
        check=False, capture_output=True, text=True, timeout=120,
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
        check=False, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False and "symlink" in payload["error"]
    assert target.read_text(encoding="utf-8") == "keep"

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_lean.py"), "--root", str(tmp_path / "missing")],
        check=False, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False and "directory" in payload["error"]


def test_verify_lean_cli_reports_exception_and_safe_report_errors(tmp_path, monkeypatch, capsys):
    import scripts.verify_lean as verify_script

    root = tmp_path / "repo"
    root.mkdir()
    report = tmp_path / "report.json"
    report.write_text("keep", encoding="utf-8")

    def boom(root, run=True):
        raise RuntimeError("lean bridge failed")

    monkeypatch.setattr(verify_script, "verify_lean_proofs", boom)
    monkeypatch.setattr(sys, "argv", ["verify_lean.py", "--root", str(root), "--report", str(report)])
    assert verify_script.main() == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False and "lean bridge failed" in payload["error"]
    assert report.read_text(encoding="utf-8") == "keep"

    outside = tmp_path / "outside"
    outside.mkdir()
    link_dir = tmp_path / "linkdir"
    link_dir.symlink_to(outside)
    monkeypatch.setattr(sys, "argv", ["verify_lean.py", "--root", str(root), "--report", str(link_dir / "report.json")])
    assert verify_script.main() == 1
    payload = json.loads(capsys.readouterr().out)
    assert "report directory must not be a symlink" in payload["error"]
    assert not (outside / "report.json").exists()


def test_verify_lean_rejects_unsafe_and_invalid_manifest_entries(tmp_path):
    root = tmp_path / "repo"
    (root / "proofs" / "lean").mkdir(parents=True)
    outside = tmp_path / "outside.lean"
    outside.write_text("theorem t : True := trivial\n", encoding="utf-8")
    (root / "proofs" / "secret.lean").symlink_to(outside)
    manifest = {"files": [
        {"path": "../outside.lean", "theorems": ["t"]},
        {"path": str(outside), "theorems": ["t"]},
        {"path": "proofs/secret.lean", "theorems": ["t"]},
        {"path": "proofs/ok.lean", "theorems": "t"},
    ]}
    (root / "proofs" / "lean" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = verify_lean_proofs(root, run=False)
    assert result["passed"] is False
    assert sum("unsafe Lean proof path" in e for e in result["errors"]) == 3
    assert any("invalid theorems list" in e for e in result["errors"])
    assert len(result["files"]) == 4 and all(not f["passed"] for f in result["files"])


def test_verify_lean_handles_non_utf8_proof_missing_manifest_and_bad_constants(tmp_path):
    root = tmp_path / "repo"
    (root / "proofs" / "lean").mkdir(parents=True)
    (root / "proofs" / "bad.lean").write_bytes(b"\xff\xfe")
    manifest = root / "proofs" / "lean" / "manifest.json"
    manifest.write_text(json.dumps({"files": [{"path": "proofs/bad.lean", "theorems": ["t"]}]}), encoding="utf-8")
    result = verify_lean_proofs(root, run=False)
    assert result["passed"] is False
    assert any("cannot read Lean proof" in e for e in result["errors"])
    assert result["files"][0]["passed"] is False

    manifest.write_text('{"files": [], "value": NaN}', encoding="utf-8")
    nonfinite = verify_lean_proofs(root, run=False)
    assert nonfinite["passed"] is False
    assert any("cannot read Lean manifest" in e for e in nonfinite["errors"])

    empty = tmp_path / "empty"
    (empty / "proofs" / "lean").mkdir(parents=True)
    missing = verify_lean_proofs(empty, run=False)
    assert missing["passed"] is False and any("manifest missing" in e for e in missing["errors"])


def test_verify_lean_rejects_symlink_manifest(tmp_path):
    root = tmp_path / "repo"
    (root / "proofs" / "lean").mkdir(parents=True)
    outside = tmp_path / "manifest.json"
    outside.write_text(json.dumps({"files": []}), encoding="utf-8")
    (root / "proofs" / "lean" / "manifest.json").symlink_to(outside)
    result = verify_lean_proofs(root, run=False)
    assert result["passed"] is False
    assert any("unsafe Lean manifest path" in e for e in result["errors"])


def test_check_lean_file_kills_hanging_lean_and_removes_partial_artifact(tmp_path, monkeypatch):
    proof = tmp_path / "proof.lean"
    proof.write_text("theorem t : True := trivial\n", encoding="utf-8")
    pidfile = tmp_path / "lean.pid"
    fake = tmp_path / "fake_lean.py"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import os, pathlib, sys, time\n"
        "sys.stdout.write('PARTIAL OUTPUT\\n')\n"
        "sys.stdout.flush()\n"
        "src = pathlib.Path(sys.argv[1])\n"
        "art = src.with_suffix('.olean')\n"
        "art.write_text('PARTIAL ARTIFACT', encoding='utf-8')\n"
        "pidfile = os.environ.get('LEAN_FAKE_PIDFILE')\n"
        "if pidfile:\n"
        "    pathlib.Path(pidfile).write_text(str(os.getpid()), encoding='utf-8')\n"
        "    pathlib.Path(pidfile + '.child').write_text('', encoding='utf-8')\n"
        "try:\n"
        "    child = os.fork()\n"
        "except AttributeError:\n"
        "    child = -1\n"
        "if child == 0:\n"
        "    time.sleep(300)\n"
        "    raise SystemExit(0)\n"
        "if child > 0 and pidfile:\n"
        "    pathlib.Path(pidfile + '.child').write_text(str(child), encoding='utf-8')\n"
        "time.sleep(300)\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    monkeypatch.setenv("LEAN_FAKE_PIDFILE", str(pidfile))

    import time as _time
    started = _time.monotonic()
    result = check_lean_file(proof, lean_bin=str(fake), timeout=1)
    elapsed = _time.monotonic() - started

    assert result["passed"] is False
    assert "timed out" in result["detail"]
    assert "PARTIAL OUTPUT" in (result.get("stdout") or "")
    assert elapsed < 8, elapsed
    # Partial artifact must have been removed.
    assert not proof.with_suffix(".olean").exists()

    # The child process must be dead.
    pid_text = pidfile.read_text(encoding="utf-8").strip()
    pid = int(pid_text)
    # give OS a moment
    _time.sleep(0.2)
    try:
        os.kill(pid, 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive, f"fake lean process {pid} still alive"

    child_pid_text = (pidfile.parent / (pidfile.name + ".child")).read_text(encoding="utf-8").strip()
    if child_pid_text:
        child_pid = int(child_pid_text)
        _time.sleep(0.2)
        try:
            os.kill(child_pid, 0)
            child_alive = True
        except ProcessLookupError:
            child_alive = False
        assert not child_alive, f"grandchild process {child_pid} still alive"
