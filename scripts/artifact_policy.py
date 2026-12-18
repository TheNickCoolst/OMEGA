"""Path allowlist for research artefacts (shared by packaging, publish and auto-merge)."""
from __future__ import annotations

from pathlib import Path, PurePosixPath

MAX_FILE_BYTES = 2_000_000


def normalize_rel(path: str) -> str:
    if not isinstance(path, str) or not path:
        raise ValueError(f"empty path: {path!r}")
    if "\\" in path:
        raise ValueError(f"backslash in path: {path!r}")
    if path.startswith("/") or path.startswith("./") or "//" in path or path.endswith("/"):
        raise ValueError(f"unsafe or non-normalised path: {path!r}")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or any(part in ("", ".") for part in path.split("/")):
        raise ValueError(f"unsafe path: {path!r}")
    return str(pure)


def allowed_artifact_file(rel: str, config: dict) -> bool:
    """True if rel is an allowed generated data path under the FreePath policy."""
    try:
        rel = normalize_rel(rel)
    except ValueError:
        return False
    exact = set(config.get("allowed_exact_files", []))
    if rel in exact:
        return True
    prefixes = tuple(config.get("allowed_artifact_prefixes", []))
    suffixes = tuple(config.get("allowed_artifact_suffixes", []))
    return any(rel.startswith(p) for p in prefixes) and rel.endswith(suffixes)


def validate_artifact_member(name: str, size: int, config: dict, max_file_bytes: int = MAX_FILE_BYTES) -> str:
    rel = normalize_rel(name)
    if not allowed_artifact_file(rel, config):
        raise ValueError(f"path not allowed by artifact policy: {name!r}")
    if size < 0 or size > max_file_bytes:
        raise ValueError(f"file too large ({size} bytes): {name!r}")
    return rel


def validate_changed_files(files: list[str], config: dict) -> list[str]:
    errors = []
    for f in files:
        try:
            rel = normalize_rel(f)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if not allowed_artifact_file(rel, config):
            errors.append(f"changed file outside allowlist: {rel}")
    return errors


def paths_from_git_status(porcelain: str) -> list[str]:
    paths = []
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        name = line[3:].strip()
        if " -> " in name:
            name = name.split(" -> ", 1)[1]
        if name:
            paths.append(name)
    return paths


def existing_allowed_paths(root: Path, config: dict) -> list[Path]:
    root = Path(root)
    out: list[Path] = []
    for prefix in config.get("allowed_artifact_prefixes", []):
        base = root / prefix.rstrip("/")
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel = str(path.relative_to(root))
            if allowed_artifact_file(rel, config) and path.stat().st_size <= MAX_FILE_BYTES:
                out.append(path)
    for rel in config.get("allowed_exact_files", []):
        path = root / rel
        if path.exists() and path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_FILE_BYTES:
            out.append(path)
    # de-duplicate while preserving order
    seen = set()
    unique = []
    for p in out:
        key = str(p.relative_to(root))
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique
