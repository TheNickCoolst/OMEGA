"""Lean 4 proof checking bridge.

FORMALLY_VERIFIED via Lean requires: the file compiles with exit code 0, the
expected theorem names are present, and no forbidden escape token appears.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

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
    text = re.sub(r"/-.*?-/", " ", text, flags=re.S)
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
    if not path.exists():
        return {"path": str(path), "passed": False, "detail": "file missing", "available": bool(lean_bin)}
    source = path.read_text(encoding="utf-8")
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
    try:
        proc = subprocess.run(
            [lean_bin, str(path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except Exception as exc:  # pragma: no cover
        return {"path": str(path), "passed": False, "detail": f"Lean execution error: {exc}", "available": True}
    passed = proc.returncode == 0 and "error" not in (proc.stderr or "").lower() and "error" not in (proc.stdout or "").lower()
    return {
        "path": str(path),
        "passed": passed,
        "available": True,
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "")[-2000:],
        "stderr": (proc.stderr or "")[-2000:],
        "detail": "compiled" if passed else "Lean reported an error",
    }


def _load_manifest(path: Path) -> tuple[dict, list[str]]:
    if not path.exists():
        return {"files": []}, []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"files": []}, [f"cannot read Lean manifest: {exc}"]
    if not isinstance(data, dict) or not isinstance(data.get("files", []), list):
        return {"files": []}, ["Lean manifest must be a mapping with a 'files' list"]
    return data, []


def verify_lean_proofs(root: Path, run: bool = True) -> dict:
    root = Path(root)
    manifest_path = root / "proofs" / "lean" / "manifest.json"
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
        path = root / rel
        name_checks = {}
        source = path.read_text(encoding="utf-8") if path.exists() else None
        if source is not None:
            clean = strip_lean_comments(source)
            for theorem in entry.get("theorems", []):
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
        "checked_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
