"""Initialise the persistent memory files from the founding research program.

Usage: python scripts/init_memory.py [--force]
Existing files are preserved unless --force is given.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mathematics.status import utc_now  # noqa: E402
from orchestrator.state import load_json, save_json_atomic, save_text_atomic  # noqa: E402

ROLES = [
    "director", "mathematics", "theoretical_physics", "discovery", "simulation",
    "verification", "critic", "optimization", "infrastructure", "archivist",
]


def _check_no_symlink_components(root: Path, target: Path) -> None:
    try:
        rel = target.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"path escapes root: {target}") from exc
    probe = root
    for part in rel.parts:
        probe = probe / part
        if probe.is_symlink():
            raise ValueError(f"refusing to use symlink path: {probe.relative_to(root)}")


def _ensure_dir(root: Path, directory: Path) -> None:
    _check_no_symlink_components(root, directory)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"path is not a directory: {directory.relative_to(root)}")
    directory.mkdir(parents=True, exist_ok=True)


def initialize_memory(root: str | Path, force: bool = False) -> list[str]:
    root = Path(root).resolve()
    if root.exists() and not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    memory_dir = root / "memory"
    _ensure_dir(root, memory_dir)
    try:
        program = load_json(root / "config" / "research_program.json")
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/research_program.json: {exc}") from exc
    if not isinstance(program, dict):
        raise ValueError("config/research_program.json must contain a JSON object")
    try:
        config = load_json(root / "config" / "omega.json")
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    now = utc_now()
    raw_tasks = program.get("tasks", [])
    if not isinstance(raw_tasks, list):
        raise ValueError("config/research_program.json tasks must be a list")
    tasks = copy.deepcopy(raw_tasks)
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("config/research_program.json tasks must contain objects")
        task.setdefault("prompt_generated", False)

    initial = {
        "research_state.json": {
            "schema_version": 1,
            "project": "PROJECT OMEGA",
            "cycle": 0,
            "status": "initialized",
            "current_focus": "Initial research program: execute T-001..T-006 and prepare T-007..T-012",
            "next_task_id": "T-001",
            "open_questions": [
                "Unification of quantum mechanics and gravity",
                "Origin of spacetime, constants and interactions",
                "Singularity resolution and black hole information",
            ],
            "last_cycle": {},
            "last_successful_verification": None,
            "next_prompt_path": None,
            "updated_at": now,
        },
        "agent_memory.json": {
            "schema_version": 1,
            "agents": {
                role: {"role": role, "last_cycle": 0, "notes": [], "stats": {}, "updated_at": now}
                for role in ROLES
            },
        },
        "task_queue.json": {"schema_version": 1, "updated_at": now, "tasks": tasks},
        "failed_approaches.json": {"schema_version": 1, "updated_at": now, "approaches": []},
        "verified_results.json": {"schema_version": 1, "updated_at": now, "claims": []},
        "checkpoint.json": {
            "schema_version": 1,
            "cycle": 0,
            "status": "initialized",
            "task_id": None,
            "next_task_id": "T-001",
            "next_task_title": "Dimensional skeleton: Planck units from G, hbar, c",
            "next_prompt_path": None,
            "next_step": "Run python scripts/run_cycle.py --task-id T-001 after tests pass.",
            "last_report": None,
            "state_hash": None,
            "pending_changes": [],
            "updated_at": now,
        },
        "resource_usage.json": {
            "schema_version": 1,
            "daily": {},
            "totals": {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0},
            "history": [],
            "limits": config.get("budget", {}) if isinstance(config.get("budget"), dict) else {},
            "updated_at": now,
        },
    }
    hyp_path = root / "hypotheses" / "registry.json"
    prompt_path = memory_dir / "next_prompt.md"
    targets = [memory_dir / name for name in initial] + [prompt_path]
    if force or not hyp_path.exists():
        _ensure_dir(root, hyp_path.parent)
        targets.append(hyp_path)
    for target in targets:
        _check_no_symlink_components(root, target)
        if target.is_symlink():
            raise ValueError(f"refusing to write through symlink: {target.relative_to(root)}")
    written = []
    for name, data in initial.items():
        path = memory_dir / name
        if force or not path.exists():
            save_json_atomic(path, data)
            written.append(name)
    if force or not prompt_path.exists():
        save_text_atomic(
            prompt_path,
            "# PROJECT OMEGA - initial next prompt\n\n"
            "Read CLAUDE.md and memory/. Run `python -m pytest` and `python scripts/verify_all.py`.\n"
            "Then execute T-001 with `python scripts/run_cycle.py --task-id T-001`.\n"
            "The Archivist will generate the complete successor prompt in memory/next_prompt.md and\n"
            "prompts/generated/.\n",
        )
        written.append("next_prompt.md")
    if force or not hyp_path.exists():
        save_json_atomic(hyp_path, {"schema_version": 1, "updated_at": now, "hypotheses": []})
        written.append("hypotheses/registry.json")
    return written


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        written = initialize_memory(args.root, force=args.force)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(f"initialised {len(written)} file(s): {', '.join(written) if written else 'none (already present)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
