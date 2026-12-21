"""Checkpoint construction and persistence."""
from __future__ import annotations

from mathematics.status import utc_now


def _int_or_none(value) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _remaining_today(store) -> int | None:
    usage = store.resource_usage if isinstance(store.resource_usage, dict) else {}
    limits = usage.get("limits") if isinstance(usage.get("limits"), dict) else {}
    max_cycles = _int_or_none(limits.get("max_cycles_per_day"))
    if max_cycles is None:
        return None
    daily = usage.get("daily") if isinstance(usage.get("daily"), dict) else {}
    day = daily.get(utc_now()[:10]) if isinstance(daily.get(utc_now()[:10]), dict) else {}
    used = _int_or_none(day.get("cycles", 0)) or 0
    return max(0, max_cycles - used)


def build_checkpoint(store, status: str, task_id: str | None, next_task: dict | None, next_prompt_path: str, report_path: str, extra: dict | None = None) -> dict:
    state = store.research_state if isinstance(store.research_state, dict) else {}
    cycle = _int_or_none(state.get("cycle", 0)) or 0
    if not isinstance(next_task, dict):
        next_task = None
    checkpoint = {
        "schema_version": 1,
        "cycle": cycle,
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
    if isinstance(extra, dict):
        checkpoint.update(extra)
    return checkpoint
