"""Path allowlist for research artefacts (shared by packaging, publish and auto-merge)."""
from __future__ import annotations

from pathlib import Path, PurePosixPath

MAX_FILE_BYTES = 2_000_000


def normalize_rel(path: str) -> str:
    if not isinstance(path, str) or not path:
        raise ValueError(f"empty path: {path!r}")
    if "\x00" in path:
        raise ValueError(f"NUL byte in path: {path!r}")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
        raise ValueError(f"control character in path: {path!r}")
    if "\\" in path:
        raise ValueError(f"backslash in path: {path!r}")
    if path.startswith("/") or path.startswith("./") or "//" in path or path.endswith("/"):
        raise ValueError(f"unsafe or non-normalised path: {path!r}")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or any(part in ("", ".") for part in path.split("/")):
        raise ValueError(f"unsafe path: {path!r}")
    return str(pure)


def _config_dict(config) -> dict:
    return config if isinstance(config, dict) else {}


def _string_list(config: dict, key: str) -> list[str]:
    value = _config_dict(config).get(key, [])
    if not isinstance(value, (list, tuple)):
        return []
    return [item for item in value if isinstance(item, str) and item]


def _prefix_matches(rel: str, prefix: str) -> bool:
    if prefix.endswith("/"):
        return rel.startswith(prefix)
    return rel == prefix or rel.startswith(prefix + "/")


def allowed_artifact_file(rel: str, config: dict) -> bool:
    """True if rel is an allowed generated data path under the FreePath policy."""
    try:
        rel = normalize_rel(rel)
    except ValueError:
        return False
    exact = set(_string_list(config, "allowed_exact_files"))
    if rel in exact:
        return True
    prefixes = _string_list(config, "allowed_artifact_prefixes")
    suffixes = tuple(_string_list(config, "allowed_artifact_suffixes"))
    if not suffixes:
        return False
    return any(_prefix_matches(rel, p) for p in prefixes) and rel.endswith(suffixes)


def validate_artifact_member(name: str, size: int, config: dict, max_file_bytes: int = MAX_FILE_BYTES) -> str:
    rel = normalize_rel(name)
    if not allowed_artifact_file(rel, config):
        raise ValueError(f"path not allowed by artifact policy: {name!r}")
    if isinstance(size, bool) or not isinstance(size, int):
        raise ValueError(f"invalid file size: {size!r}")
    if isinstance(max_file_bytes, bool) or not isinstance(max_file_bytes, int) or max_file_bytes <= 0:
        raise ValueError(f"invalid max_file_bytes: {max_file_bytes!r}")
    if size < 0 or size > max_file_bytes:
        raise ValueError(f"file too large ({size} bytes): {name!r}")
    return rel


def validate_changed_files(files: list[str], config: dict) -> list[str]:
    errors = []
    if not isinstance(files, (list, tuple)):
        return [f"changed files must be a list, got {type(files).__name__}"]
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
    if not isinstance(porcelain, str):
        return []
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
    root = Path(root).resolve()
    root_resolved = root
    out: list[Path] = []
    seen = set()

    def _add(path: Path) -> None:
        try:
            if path.is_symlink() or not path.is_file():
                return
            resolved = path.resolve()
            if not resolved.is_relative_to(root_resolved):
                return
            rel = str(path.relative_to(root))
            if not allowed_artifact_file(rel, config):
                return
            size = path.stat().st_size
        except (OSError, ValueError):
            return
        if size > MAX_FILE_BYTES:
            return
        if rel not in seen:
            seen.add(rel)
            out.append(path)

    for prefix in _string_list(config, "allowed_artifact_prefixes"):
        base = root / prefix.rstrip("/")
        try:
            if base.is_symlink() or not base.exists():
                continue
            base_resolved = base.resolve()
            if not base_resolved.is_relative_to(root_resolved):
                continue
            entries = sorted(base.rglob("*"))
        except OSError:
            continue
        for path in entries:
            # Reject any path reached through a symlinked directory component.
            rel_parts = path.relative_to(root).parts
            probe = root
            escaped = False
            for part in rel_parts:
                probe = probe / part
                if probe.is_symlink():
                    escaped = True
                    break
            if escaped:
                continue
            _add(path)
    for rel in _string_list(config, "allowed_exact_files"):
        if normalize_rel(rel) != rel:
            continue
        _add(root / rel)
    return out
