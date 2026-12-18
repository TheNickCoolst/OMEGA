"""Validate and apply a research artefact archive inside the trusted publish job.

Security notes:
- Runs from the trusted main checkout, never from the artifact.
- Every tar member is checked: regular file, allowed path, size limit.
- Cycle numbers must be exactly current + 1; stale artifacts are skipped.
- Artifact content is data only (.json/.md/.html/.js/.css/.txt) and is never executed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import load_json, save_json_atomic  # noqa: E402
from scripts.artifact_policy import validate_artifact_member  # noqa: E402

PUBLISHABLE_STATUSES = {"completed", "planning", "failed"}
MAX_MEMBERS = 2000
MAX_FILE_BYTES = 2_000_000


def _write_github_output(values: dict) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if not target:
        return
    with open(target, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            handle.write(f"{key}={value}\n")


def publish(artifact: str | Path, root: str | Path) -> dict:
    root = Path(root).resolve()
    config = load_json(root / "config" / "omega.json")
    state = load_json(root / "memory" / "research_state.json", {})
    current_cycle = int(state.get("cycle", 0))
    max_total = int((config.get("budget") or {}).get("artifact_max_bytes", 8_000_000))

    with tarfile.open(artifact, "r:gz") as tf:
        members = tf.getmembers()
        if len(members) > MAX_MEMBERS:
            raise ValueError(f"too many members in artifact: {len(members)}")
        meta_member = next((m for m in members if m.name == "artifact_meta.json"), None)
        if meta_member is None or not meta_member.isfile():
            raise ValueError("artifact_meta.json missing from artifact")
        meta = json.loads(tf.extractfile(meta_member).read().decode("utf-8"))
        status = meta.get("status")
        cycle = int(meta.get("cycle", 0))
        if status not in PUBLISHABLE_STATUSES:
            result = {"publish": "skipped", "reason": f"status {status!r} has nothing to publish", "cycle": cycle}
            _write_github_output({"publish": "skipped", "status": str(status), "cycle": str(cycle), "task_id": ""})
            return result
        if cycle <= current_cycle:
            result = {"publish": "skipped", "reason": f"stale or duplicate artifact: cycle {cycle} <= current {current_cycle}", "cycle": cycle}
            _write_github_output({"publish": "skipped", "status": str(status), "cycle": str(cycle), "task_id": str(meta.get("task_id") or "")})
            return result
        if cycle != current_cycle + 1:
            raise ValueError(f"cycle gap: artifact cycle {cycle} != current {current_cycle} + 1")

        validated: list[tuple[str, bytes]] = []
        total = 0
        for member in members:
            if member.name == "artifact_meta.json":
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise ValueError(f"artifact member is not a regular file: {member.name!r}")
            rel = validate_artifact_member(member.name, member.size, config, max_file_bytes=MAX_FILE_BYTES)
            total += member.size
            if total > max_total:
                raise ValueError(f"artifact exceeds size limit {max_total} bytes")
            extracted = tf.extractfile(member)
            if extracted is None:
                raise ValueError(f"cannot read artifact member {rel!r}")
            validated.append((rel, extracted.read()))

    for rel, data in validated:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

    summary = {
        "publish": "applied",
        "cycle": cycle,
        "status": status,
        "task_id": meta.get("task_id"),
        "title": meta.get("title"),
        "files": len(validated),
        "bytes": total,
        "claims": meta.get("claims", {}),
    }
    # keep the applied metadata for the next trusted step (open_research_pr.py)
    save_json_atomic(root / "memory" / ".last_publish_meta.json", meta)
    _write_github_output({
        "publish": "applied",
        "status": str(status),
        "cycle": str(cycle),
        "task_id": str(meta.get("task_id") or ""),
        "title": str(meta.get("title") or ""),
    })
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    try:
        result = publish(args.artifact, args.root)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"publish": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
