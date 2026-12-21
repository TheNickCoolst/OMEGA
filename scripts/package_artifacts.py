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

from orchestrator.state import json_safe, load_json  # noqa: E402
from scripts.artifact_policy import existing_allowed_paths  # noqa: E402


def _safe_int(value, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        body = text[1:] if text[:1] in ("+", "-") else text
        if body.isdigit():
            try:
                return int(text)
            except ValueError:
                return default
    return default


def package_artifacts(root: str | Path, out: str | Path, run_id: str | None = None) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    try:
        config = load_json(root / "config" / "omega.json", {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    try:
        state = load_json(root / "memory" / "research_state.json", {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read memory/research_state.json: {exc}") from exc
    if not isinstance(state, dict):
        raise ValueError("memory/research_state.json must contain a JSON object")
    last = state.get("last_cycle")
    if not isinstance(last, dict):
        last = {}
    status = last.get("status") if isinstance(last.get("status"), str) and last.get("status") else "idle"
    budget = config.get("budget") if isinstance(config.get("budget"), dict) else {}
    max_total = _safe_int(budget.get("artifact_max_bytes", 8_000_000), 8_000_000)
    if max_total <= 0:
        raise ValueError("artifact_max_bytes must be positive")
    meta = {
        "cycle": _safe_int(state.get("cycle", 0), 0),
        "status": status,
        "task_id": last.get("task_id"),
        "title": last.get("title"),
        "claims": last.get("claims", {}) if isinstance(last.get("claims", {}), dict) else {},
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    files = existing_allowed_paths(root, config)
    total = 0
    included = []
    for path in files:
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if not path.resolve().is_relative_to(root):
                continue
            size = path.stat().st_size
        except OSError:
            continue
        if total + size > max_total:
            continue
        total += size
        included.append(path)
    out_path = Path(out)
    if out_path.is_symlink():
        raise ValueError("output path must not be a symlink")
    if out_path.exists() and out_path.is_dir():
        raise ValueError("output path must be a file, not a directory")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_path, "w:gz") as tf:
        for path in included:
            rel = str(path.relative_to(root))
            tf.add(path, arcname=rel, recursive=False)
        data = (json.dumps(json_safe(meta), indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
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
    try:
        package_artifacts(args.root, args.out, run_id=args.run_id)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
