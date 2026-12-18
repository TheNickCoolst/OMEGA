"""Checkpoint construction and persistence."""
from __future__ import annotations

from mathematics.status import utc_now


def _remaining_today(store) -> int | None:
    usage = store.resource_usage or {}
    max_cycles = (usage.get("limits") or {}).get("max_cycles_per_day")
    if max_cycles is None:
        return None
    used = int(((usage.get("daily") or {}).get(utc_now()[:10]) or {}).get("cycles", 0))
    return max(0, int(max_cycles) - used)


def build_checkpoint(store, status: str, task_id: str | None, next_task: dict | None, next_prompt_path: str, report_path: str, extra: dict | None = None) -> dict:
    checkpoint = {
        "schema_version": 1,
        "cycle": int(store.research_state.get("cycle", 0)),
        "status": status,
        "task_id": task_id,
        "next_task_id": next_task.get("id") if next_task else None,
        "next_task_title": next_task.get("title") if next_task else None,
        "next_prompt_path": next_prompt_path,
        "next_step": "A new session must read memory/next_prompt.md and prompts/generated/ before any work.",
        "last_report": report_path,
        "state_hash": store.state_hash(),
        "pending_changes": [],
        "updated_at": utc_now(),
        "budget_remaining_today": _remaining_today(store),
    }
    if extra:
        checkpoint.update(extra)
    return checkpoint
