"""Package generated research artefacts for the publish job.

The archive contains only allowed data files (regular files, size-limited) plus
artifact_meta.json. The publish job re-validates every member before writing.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json  # noqa: E402
from scripts.artifact_policy import existing_allowed_paths  # noqa: E402


def package_artifacts(root: str | Path, out: str | Path, run_id: str | None = None) -> dict:
    root = Path(root).resolve()
    config = load_json(root / "config" / "omega.json")
    state = load_json(root / "memory" / "research_state.json", {})
    last = state.get("last_cycle") or {}
    status = last.get("status") or "idle"
    meta = {
        "cycle": int(state.get("cycle", 0)),
        "status": status,
        "task_id": last.get("task_id"),
        "title": last.get("title"),
        "claims": last.get("claims", {}),
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    files = existing_allowed_paths(root, config)
    max_total = int((config.get("budget") or {}).get("artifact_max_bytes", 8_000_000))
    total = 0
    included = []
    for path in files:
        size = path.stat().st_size
        if total + size > max_total:
            continue
        total += size
        included.append(path)
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_path, "w:gz") as tf:
        for path in included:
            rel = str(path.relative_to(root))
            tf.add(path, arcname=rel, recursive=False)
        data = (json.dumps(meta, indent=2) + "\n").encode("utf-8")
        info = tarfile.TarInfo("artifact_meta.json")
        info.size = len(data)
        info.mtime = int(datetime.now(timezone.utc).timestamp())
        tf.addfile(info, io.BytesIO(data))
    summary = {
        "out": str(out_path),
        "cycle": meta["cycle"],
        "status": status,
        "task_id": meta["task_id"],
        "files": len(included),
        "bytes": out_path.stat().st_size,
    }
    print(json.dumps(summary, indent=2))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", required=True)
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()
    package_artifacts(args.root, args.out, run_id=args.run_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
