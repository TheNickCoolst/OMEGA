"""Daily and per-cycle resource accounting for the 0 EUR FreePath budget."""
from __future__ import annotations

import math
from datetime import datetime, timezone

from orchestrator.state import json_safe


def _as_dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _as_int(value, default: int) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _as_float(value, default: float) -> float:
    if isinstance(value, bool):
        return default
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return result if math.isfinite(result) else default


def _day_entry() -> dict:
    return {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0}


class Budget:
    def __init__(self, usage: dict, cfg: dict, now: datetime | None = None):
        if not isinstance(usage, dict):
            usage = {}
        self.usage = usage
        self.cfg = dict(cfg) if isinstance(cfg, dict) else {}
        self.now = now or datetime.now(timezone.utc)
        self.today = self.now.date().isoformat()
        self._ensure_day()

    def _ensure_day(self) -> None:
        daily = self.usage.get("daily")
        if not isinstance(daily, dict):
            daily = {}
            self.usage["daily"] = daily
        if not isinstance(daily.get(self.today), dict):
            daily[self.today] = _day_entry()
        self.day = daily[self.today]
        for key in ("cycles", "llm_calls", "llm_tokens"):
            self.day[key] = _as_int(self.day.get(key), 0)
        self.day["runtime_seconds"] = _as_float(self.day.get("runtime_seconds"), 0.0)
        for key in sorted(daily.keys(), key=str)[:-14]:
            del daily[key]
        self.usage["limits"] = json_safe(dict(self.cfg))
        totals = self.usage.get("totals")
        if not isinstance(totals, dict):
            totals = _day_entry()
            self.usage["totals"] = totals
        for key in ("cycles", "llm_calls", "llm_tokens"):
            totals[key] = _as_int(totals.get(key), 0)
        totals["runtime_seconds"] = _as_float(totals.get("runtime_seconds"), 0.0)
        if not isinstance(self.usage.get("history"), list):
            self.usage["history"] = []

    def can_run(self) -> tuple[bool, str]:
        limit = _as_int(self.cfg.get("max_cycles_per_day", 12), 12)
        used = _as_int(self.day.get("cycles", 0), 0)
        if used >= limit:
            return False, f"daily cycle limit reached ({used}/{limit})"
        runtime_limit = _as_float(self.cfg.get("max_runtime_seconds_per_cycle", 900), 900.0)
        if runtime_limit <= 0:
            return False, "invalid runtime budget"
        return True, "ok"

    def remaining_today(self) -> int:
        limit = _as_int(self.cfg.get("max_cycles_per_day", 12), 12)
        used = _as_int(self.day.get("cycles", 0), 0)
        return max(0, limit - used)

    def record(self, cycle: int, task_id: str | None, status: str, runtime_seconds: float, llm_stats: dict | None = None) -> None:
        llm_stats = _as_dict(llm_stats)
        runtime = _as_float(runtime_seconds, 0.0)
        if runtime < 0:
            runtime = 0.0
        runtime = round(runtime, 3)
        calls = max(0, _as_int(llm_stats.get("calls", 0), 0))
        tokens = max(0, _as_int(llm_stats.get("total_tokens", 0), 0))
        fallbacks = max(0, _as_int(llm_stats.get("fallbacks", 0), 0))
        self.day["cycles"] = _as_int(self.day.get("cycles", 0), 0) + 1
        self.day["runtime_seconds"] = round(_as_float(self.day.get("runtime_seconds", 0.0), 0.0) + runtime, 3)
        self.day["llm_calls"] = _as_int(self.day.get("llm_calls", 0), 0) + calls
        self.day["llm_tokens"] = _as_int(self.day.get("llm_tokens", 0), 0) + tokens
        totals = self.usage.get("totals")
        if not isinstance(totals, dict):
            totals = _day_entry()
            self.usage["totals"] = totals
        totals["cycles"] = _as_int(totals.get("cycles", 0), 0) + 1
        totals["runtime_seconds"] = round(_as_float(totals.get("runtime_seconds", 0.0), 0.0) + runtime, 3)
        totals["llm_calls"] = _as_int(totals.get("llm_calls", 0), 0) + calls
        totals["llm_tokens"] = _as_int(totals.get("llm_tokens", 0), 0) + tokens
        history = self.usage.get("history")
        if not isinstance(history, list):
            history = []
            self.usage["history"] = history
        history.append({
            "date": self.today,
            "cycle": cycle,
            "task_id": task_id,
            "status": status,
            "runtime_seconds": runtime,
            "llm_calls": calls,
            "llm_tokens": tokens,
            "llm_backend": llm_stats.get("backend", "deterministic"),
            "llm_model": llm_stats.get("model", "rule-based-scaffold"),
            "llm_fallbacks": fallbacks,
            "timestamp": self.now.replace(microsecond=0).isoformat(),
        })
        if len(history) > 60:
            del history[:-60]
        self.usage["limits"] = json_safe(dict(self.cfg))
        self.usage["updated_at"] = self.now.replace(microsecond=0).isoformat()

    def summary(self) -> dict:
        totals = self.usage.get("totals")
        return {
            "date": self.today,
            "cycles_today": _as_int(self.day.get("cycles", 0), 0),
            "max_cycles_per_day": _as_int(self.cfg.get("max_cycles_per_day", 12), 12),
            "remaining_today": self.remaining_today(),
            "runtime_seconds_today": _as_float(self.day.get("runtime_seconds", 0.0), 0.0),
            "llm_calls_today": _as_int(self.day.get("llm_calls", 0), 0),
            "llm_tokens_today": _as_int(self.day.get("llm_tokens", 0), 0),
            "max_llm_calls_per_cycle": _as_int(self.cfg.get("max_llm_calls_per_cycle", 6), 6),
            "max_llm_tokens_per_cycle": _as_int(self.cfg.get("max_llm_tokens_per_cycle", 3000), 3000),
            "totals": json_safe(dict(totals)) if isinstance(totals, dict) else {},
        }
