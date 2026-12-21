"""Check all Lean 4 proofs listed in proofs/lean/manifest.json.

Exits non-zero if Lean is unavailable, a forbidden token (sorry/axiom/...) is
present, an expected theorem is missing, or compilation fails.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import json_safe, save_json_atomic
from verification.lean import verify_lean_proofs


def _report_path(raw: str | None, root: Path) -> Path:
    out = Path(raw) if raw else root / "reports" / "formal-proofs-report.json"
    if out.is_symlink():
        raise ValueError("report path must not be a symlink")
    if out.exists() and out.is_dir():
        raise ValueError("report path must be a file, not a directory")
    if out.parent.is_symlink():
        raise ValueError("report directory must not be a symlink")
    if out.parent.exists() and not out.parent.is_dir():
        raise ValueError("report directory is not a directory")
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--report", default=None)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        if not root.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        out = _report_path(args.report, root)
        result = verify_lean_proofs(root, run=True)
        if not isinstance(result, dict):
            raise TypeError("Lean verification returned a non-object result")
        save_json_atomic(out, result)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"passed": False, "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    files = result.get("files")
    if not isinstance(files, list):
        files = []
    errors = result.get("errors")
    if not isinstance(errors, list):
        errors = []
    ok = bool(result.get("available")) and bool(result.get("passed"))
    summary = {
        "passed": ok,
        "available": result.get("available"),
        "lean_bin": result.get("lean_bin"),
        "errors": errors,
        "files": [{k: f.get(k) for k in ("path", "passed", "detail")} for f in files if isinstance(f, dict)],
        "report": str(out),
    }
    print(json.dumps(json_safe(summary), indent=2, allow_nan=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
