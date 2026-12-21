"""Persistent memory store with atomic writes and schema validation."""
from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path

from mathematics.status import sha256_of, utc_now

MEMORY_FILES = {
    "research_state": "research_state.json",
    "agent_memory": "agent_memory.json",
    "task_queue": "task_queue.json",
    "failed_approaches": "failed_approaches.json",
    "verified_results": "verified_results.json",
    "checkpoint": "checkpoint.json",
    "resource_usage": "resource_usage.json",
}
REQUIRED_MEMORY = list(MEMORY_FILES.values()) + ["next_prompt.md"]


def load_json(path: str | Path, default=None):
    path = Path(path)
    if not path.exists():
        return default if default is not None else {}
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def json_safe(obj):
    """Return a strict-JSON-safe copy with non-finite floats as canonical strings.

    Python writes bare NaN/Infinity by default, which is not valid JSON. Match
    stable_for_hash by mapping non-finite floats to "nan", "inf" and "-inf".
    """
    if isinstance(obj, float):
        if math.isnan(obj):
            return "nan"
        if math.isinf(obj):
            return "inf" if obj > 0 else "-inf"
        return obj
    if isinstance(obj, dict):
        return {k: json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    return obj


def save_json_atomic(path: str | Path, data) -> None:
    safe = json_safe(data)
    _atomic_write_text(Path(path), json.dumps(safe, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def save_text_atomic(path: str | Path, text: str) -> None:
    _atomic_write_text(Path(path), text)


def bounded_append(items: list, item, max_len: int = 100) -> list:
    items.append(item)
    if len(items) > max_len:
        del items[:-max_len]
    return items


class MemoryStore:
    """Loads and saves the seven JSON memory files plus next_prompt.md."""

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.memory_dir = self.root / "memory"
        self.research_state: dict = {}
        self.agent_memory: dict = {}
        self.task_queue: dict = {}
        self.failed_approaches: dict = {}
        self.verified_results: dict = {}
        self.checkpoint: dict = {}
        self.resource_usage: dict = {}
        self.next_prompt: str = ""

    def load(self) -> "MemoryStore":
        missing = [name for name in REQUIRED_MEMORY if not (self.memory_dir / name).exists()]
        if missing:
            raise FileNotFoundError(f"missing memory file(s): {', '.join(missing)}")
        for attr, fname in MEMORY_FILES.items():
            setattr(self, attr, json.loads((self.memory_dir / fname).read_text(encoding="utf-8")))
        self.next_prompt = (self.memory_dir / "next_prompt.md").read_text(encoding="utf-8")
        return self

    def save(self, names: list[str] | None = None) -> None:
        for attr in names or list(MEMORY_FILES.keys()):
            save_json_atomic(self.memory_dir / MEMORY_FILES[attr], getattr(self, attr))

    def save_next_prompt(self, text: str) -> None:
        self.next_prompt = text
        save_text_atomic(self.memory_dir / "next_prompt.md", text)

    def validate(self) -> list[str]:
        errors = []
        if not isinstance(self.research_state.get("cycle"), int):
            errors.append("research_state.cycle must be an integer")
        for key in ("current_focus", "status"):
            if key not in self.research_state:
                errors.append(f"research_state missing {key}")
        if not isinstance(self.agent_memory.get("agents"), dict):
            errors.append("agent_memory.agents must be an object")
        if not isinstance(self.task_queue.get("tasks"), list):
            errors.append("task_queue.tasks must be a list")
        if not isinstance(self.failed_approaches.get("approaches"), list):
            errors.append("failed_approaches.approaches must be a list")
        if not isinstance(self.verified_results.get("claims"), list):
            errors.append("verified_results.claims must be a list")
        if not isinstance(self.checkpoint.get("cycle"), int):
            errors.append("checkpoint.cycle must be an integer")
        if not isinstance(self.resource_usage.get("daily"), dict):
            errors.append("resource_usage.daily must be an object")
        if not isinstance(self.resource_usage.get("history"), list):
            errors.append("resource_usage.history must be a list")
        return errors

    def state_hash(self) -> str:
        return sha256_of({
            "research_state": self.research_state,
            "verified_results": self.verified_results,
            "task_queue": self.task_queue,
            "failed_approaches": self.failed_approaches,
        })

    def update_agent_memory(self, role: str, cycle: int, notes: list[str] | None = None, stats: dict | None = None) -> None:
        agents = self.agent_memory.setdefault("agents", {})
        entry = agents.setdefault(role, {"role": role, "last_cycle": 0, "notes": [], "stats": {}})
        entry["last_cycle"] = cycle
        entry["updated_at"] = utc_now()
        if notes:
            for note in notes:
                bounded_append(entry.setdefault("notes", []), f"cycle {cycle}: {note}", max_len=12)
        if stats:
            current = entry.setdefault("stats", {})
            for key, value in stats.items():
                if key.startswith("last_"):
                    current[key] = value
                elif isinstance(value, (int, float)) and not isinstance(value, bool) and isinstance(current.get(key), (int, float)):
                    current[key] = current.get(key, 0) + value
                else:
                    current[key] = value
