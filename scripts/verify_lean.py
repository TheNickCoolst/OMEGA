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

from verification.lean import verify_lean_proofs  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--report", default=None)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    result = verify_lean_proofs(root, run=True)
    out = Path(args.report) if args.report else root / "reports" / "formal-proofs-report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    ok = bool(result.get("available")) and bool(result.get("passed"))
    print(json.dumps({
        "passed": ok,
        "available": result.get("available"),
        "lean_bin": result.get("lean_bin"),
        "errors": result.get("errors", []),
        "files": [{k: f.get(k) for k in ("path", "passed", "detail")} for f in result.get("files", [])],
        "report": str(out),
    }, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
