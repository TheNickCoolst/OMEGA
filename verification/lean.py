"""Lean 4 proof checking bridge.

FORMALLY_VERIFIED via Lean requires: the file compiles with exit code 0, the
expected theorem names are present, and no forbidden escape token appears.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from orchestrator.state import safe_path

FORBIDDEN_TOKENS = ("sorry", "admit", "axiom", "unsafe", "implemented_by", "native_decide")


def find_lean() -> str | None:
    binary = shutil.which("lean")
    if binary:
        return binary
    candidate = Path.home() / ".elan" / "bin" / "lean"
    if candidate.exists():
        return str(candidate)
    return None


def strip_lean_comments(text: str) -> str:
    """Remove line comments and nested block comments for token scanning."""
    text = re.sub(r"/-.*?-/", " ", text, flags=re.DOTALL)
    text = re.sub(r"--[^\n]*", " ", text)
    return text


def scan_source(text: str) -> list[str]:
    clean = strip_lean_comments(text)
    found = []
    for token in FORBIDDEN_TOKENS:
        if re.search(rf"\b{re.escape(token)}\b", clean):
            found.append(token)
    return found


def check_lean_file(path: Path, lean_bin: str | None = None, timeout: int = 180) -> dict:
    path = Path(path)
    if path.is_symlink():
        return {"path": str(path), "passed": False, "detail": "file is a symlink", "available": bool(lean_bin)}
    if not path.exists():
        return {"path": str(path), "passed": False, "detail": "file missing", "available": bool(lean_bin)}
    if not path.is_file():
        return {"path": str(path), "passed": False, "detail": "file is not a regular file", "available": bool(lean_bin)}
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {"path": str(path), "passed": False, "detail": f"cannot read file: {exc}", "available": bool(lean_bin)}
    forbidden = scan_source(source)
    if forbidden:
        return {
            "path": str(path),
            "passed": False,
            "detail": f"forbidden proof escape token(s): {', '.join(forbidden)}",
            "available": bool(lean_bin),
            "forbidden_tokens": forbidden,
        }
    if not lean_bin:
        return {"path": str(path), "passed": False, "detail": "Lean binary not found", "available": False}
    # Track artifact files that may be partially created by the verifier so we
    # can remove leftovers if the process is killed on timeout.
    artifact_candidates = (path.with_suffix(".olean"), path.with_suffix(".ilean"))
    artifact_before = {}
    for candidate in artifact_candidates:
        try:
            if candidate.exists():
                artifact_before[candidate] = candidate.stat().st_mtime_ns
        except OSError:
            pass
    proc = None
    stdout = ""
    stderr = ""
    timed_out = False
    try:
        proc = subprocess.Popen(
            [lean_bin, str(path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            # Kill the whole process group so grandchildren cannot keep running.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.kill()
                except (ProcessLookupError, OSError):
                    pass
            try:
                stdout, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except (ProcessLookupError, OSError):
                    pass
                stdout, stderr = proc.communicate()
    except Exception as exc:  # noqa: BLE001
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.kill()
                except (ProcessLookupError, OSError):
                    pass
            try:
                proc.wait(timeout=5)
            except (subprocess.TimeoutExpired, OSError):
                pass
        return {"path": str(path), "passed": False, "detail": f"Lean execution error: {exc}", "available": True}
    if timed_out:
        # Remove partial proof artifacts created during the timed-out run.
        for candidate in artifact_candidates:
            try:
                if candidate.exists():
                    mtime = candidate.stat().st_mtime_ns
                    if candidate not in artifact_before or mtime != artifact_before[candidate]:
                        candidate.unlink(missing_ok=True)
            except OSError:
                pass
        # Ensure the process is fully reaped.
        try:
            proc.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            try:
                proc.kill()
                proc.wait(timeout=5)
            except (ProcessLookupError, OSError, subprocess.TimeoutExpired):
                pass
        return {
            "path": str(path),
            "passed": False,
            "detail": f"Lean timed out after {timeout}s",
            "available": True,
            "stdout": (stdout or "")[-2000:],
            "stderr": (stderr or "")[-2000:],
        }
    passed = proc.returncode == 0 and "error" not in (stderr or "").lower() and "error" not in (stdout or "").lower()
    return {
        "path": str(path),
        "passed": passed,
        "available": True,
        "returncode": proc.returncode,
        "stdout": (stdout or "")[-2000:],
        "stderr": (stderr or "")[-2000:],
        "detail": "compiled" if passed else "Lean reported an error",
    }


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")


def _load_manifest(path: Path) -> tuple[dict, list[str]]:
    if path.is_symlink():
        return {"files": []}, [f"unsafe Lean manifest path: refusing symlink path: {path.name}"]
    if not path.exists():
        return {"files": []}, [f"Lean manifest missing: {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    except (OSError, ValueError) as exc:
        return {"files": []}, [f"cannot read Lean manifest: {exc}"]
    if not isinstance(data, dict) or not isinstance(data.get("files", []), list):
        return {"files": []}, ["Lean manifest must be a mapping with a 'files' list"]
    return data, []


def verify_lean_proofs(root: Path, run: bool = True) -> dict:
    root = Path(root).resolve()
    manifest_path = root / "proofs" / "lean" / "manifest.json"
    manifest: dict
    errors: list[str]
    try:
        safe_path(root, manifest_path)
    except ValueError as exc:
        manifest, errors = {"files": []}, [f"unsafe Lean manifest path: {exc}"]
    else:
        manifest, errors = _load_manifest(manifest_path)
    lean_bin = find_lean()
    results = []
    for entry in manifest.get("files", []):
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not entry["path"]:
            errors.append(f"invalid Lean manifest entry: {entry!r}")
            results.append({
                "path": str(entry.get("path") if isinstance(entry, dict) else entry),
                "passed": False,
                "available": bool(lean_bin),
                "detail": "invalid manifest entry",
                "theorems_present": {},
            })
            continue
        rel = entry["path"]
        try:
            path = safe_path(root, root / rel)
        except ValueError as exc:
            errors.append(f"unsafe Lean proof path {rel!r}: {exc}")
            results.append({
                "path": rel,
                "passed": False,
                "available": bool(lean_bin),
                "detail": f"unsafe proof path: {exc}",
                "theorems_present": {},
            })
            continue
        if path.exists() and not path.is_file():
            errors.append(f"Lean proof path is not a regular file: {rel!r}")
            results.append({
                "path": rel,
                "passed": False,
                "available": bool(lean_bin),
                "detail": "proof path is not a regular file",
                "theorems_present": {},
            })
            continue
        raw_theorems = entry.get("theorems", [])
        if not isinstance(raw_theorems, list) or not all(isinstance(t, str) and t for t in raw_theorems):
            errors.append(f"invalid theorems list in Lean manifest entry: {rel!r}")
            results.append({
                "path": rel,
                "passed": False,
                "available": bool(lean_bin),
                "detail": "invalid theorems list",
                "theorems_present": {},
            })
            continue
        source = None
        if path.exists():
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"cannot read Lean proof {rel!r}: {exc}")
                results.append({
                    "path": rel,
                    "passed": False,
                    "available": bool(lean_bin),
                    "detail": f"cannot read proof file: {exc}",
                    "theorems_present": {},
                })
                continue
        name_checks = {}
        if source is not None:
            clean = strip_lean_comments(source)
            for theorem in raw_theorems:
                name_checks[theorem] = bool(re.search(rf"\btheorem\s+{re.escape(theorem)}\b", clean))
        theorem_error = None
        if not all(name_checks.values()):
            theorem_error = f"missing expected theorem(s): {[k for k, v in name_checks.items() if not v]}"
        if not run:
            res = {"path": rel, "passed": True, "available": bool(lean_bin), "detail": "skipped by request", "theorems_present": name_checks}
            if source is None:
                res["passed"] = False
                res["detail"] = "file missing"
            else:
                forbidden = scan_source(source)
                if forbidden:
                    res["passed"] = False
                    res["detail"] = f"forbidden proof escape token(s): {', '.join(forbidden)}"
                    res["forbidden_tokens"] = forbidden
            if theorem_error:
                res["passed"] = False
                res["detail"] = theorem_error
            results.append(res)
            continue
        res = check_lean_file(path, lean_bin)
        res["theorems_present"] = name_checks
        if theorem_error:
            res["passed"] = False
            res["detail"] = theorem_error
        results.append(res)
    passed = not errors and bool(results) and all(r["passed"] for r in results)
    return {
        "tool": "Lean 4",
        "toolchain_tested": manifest.get("toolchain_tested", ""),
        "lean_bin": lean_bin,
        "available": bool(lean_bin),
        "run": run,
        "files": results,
        "errors": errors,
        "passed": passed,
        "checked_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
    }
