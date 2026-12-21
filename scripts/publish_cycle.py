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
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.state import json_safe, load_json, safe_path, save_json_atomic  # noqa: E402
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
            text = str(value).replace("\r", " ").replace("\n", " ")
            handle.write(f"{key}={text}\n")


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


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")


def _write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def publish(artifact: str | Path, root: str | Path) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    config_path = root / "config" / "omega.json"
    try:
        safe_path(root, config_path)
    except ValueError as exc:
        raise ValueError(f"unsafe config path: {exc}") from exc
    try:
        config = load_json(config_path, {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    state_path = root / "memory" / "research_state.json"
    try:
        safe_path(root, state_path)
    except ValueError as exc:
        raise ValueError(f"unsafe memory path: {exc}") from exc
    try:
        state = load_json(state_path, {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read memory/research_state.json: {exc}") from exc
    if not isinstance(state, dict):
        raise ValueError("memory/research_state.json must contain a JSON object")
    current_cycle = _safe_int(state.get("cycle", 0), 0)
    budget = config.get("budget") if isinstance(config.get("budget"), dict) else {}
    max_total = _safe_int(budget.get("artifact_max_bytes", 8_000_000), 8_000_000)
    if max_total <= 0:
        raise ValueError("artifact_max_bytes must be positive")

    artifact_path = Path(artifact)
    if artifact_path.is_symlink():
        raise ValueError("artifact path must not be a symlink")
    if artifact_path.exists() and not artifact_path.is_file():
        raise ValueError("artifact path must be a regular file")
    try:
        archive = tarfile.open(artifact_path, "r:gz")
    except (tarfile.TarError, OSError) as exc:
        raise ValueError(f"cannot read artifact archive: {exc}") from exc
    with archive as tf:
        members = tf.getmembers()
        if len(members) > MAX_MEMBERS:
            raise ValueError(f"too many members in artifact: {len(members)}")
        names = [m.name for m in members]
        if len(names) != len(set(names)):
            duplicate = next(name for name in names if names.count(name) > 1)
            raise ValueError(f"duplicate artifact member: {duplicate!r}")
        meta_member = next((m for m in members if m.name == "artifact_meta.json"), None)
        if meta_member is None or not meta_member.isfile():
            raise ValueError("artifact_meta.json missing from artifact")
        if meta_member.size > MAX_FILE_BYTES:
            raise ValueError(f"artifact_meta.json exceeds size limit {MAX_FILE_BYTES} bytes")
        extracted_meta = tf.extractfile(meta_member)
        if extracted_meta is None:
            raise ValueError("cannot read artifact_meta.json from artifact")
        try:
            meta = json.loads(extracted_meta.read().decode("utf-8"), parse_constant=_reject_constant)
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError(f"artifact_meta.json is not valid JSON: {exc}") from exc
        if not isinstance(meta, dict):
            raise ValueError("artifact_meta.json must contain a JSON object")
        status = meta.get("status")
        raw_cycle = meta.get("cycle", 0)
        cycle = _safe_int(raw_cycle, -1)
        if cycle < 0:
            raise ValueError(f"artifact_meta.json has invalid cycle: {raw_cycle!r}")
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

    destinations = []
    for rel, data in validated:
        try:
            dest = safe_path(root, root / rel)
        except ValueError as exc:
            raise ValueError(f"unsafe artifact destination {rel!r}: {exc}") from exc
        if dest.exists() and not dest.is_file():
            raise ValueError(f"artifact destination is not a regular file: {rel!r}")
        destinations.append((dest, data))

    meta_path = root / "memory" / ".last_publish_meta.json"
    try:
        meta_path = safe_path(root, meta_path)
    except ValueError as exc:
        raise ValueError(f"unsafe publish metadata path: {exc}") from exc
    if meta_path.exists() and not meta_path.is_file():
        raise ValueError("publish metadata path is not a regular file")

    for dest, data in destinations:
        _write_bytes_atomic(dest, data)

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
    save_json_atomic(meta_path, meta)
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
    print(json.dumps(json_safe(result), indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
