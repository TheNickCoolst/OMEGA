"""Daily and per-cycle resource accounting for the 0 EUR FreePath budget."""
from __future__ import annotations

from datetime import datetime, timezone


class Budget:
    def __init__(self, usage: dict, cfg: dict, now: datetime | None = None):
        self.usage = usage
        self.cfg = dict(cfg)
        self.now = now or datetime.now(timezone.utc)
        self.today = self.now.date().isoformat()
        self._ensure_day()

    def _ensure_day(self) -> None:
        daily = self.usage.setdefault("daily", {})
        if self.today not in daily:
            daily[self.today] = {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0}
        self.day = daily[self.today]
        for key in sorted(daily.keys())[:-14]:
            del daily[key]
        self.usage["limits"] = dict(self.cfg)
        self.usage.setdefault("totals", {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0})
        self.usage.setdefault("history", [])

    def can_run(self) -> tuple[bool, str]:
        limit = int(self.cfg.get("max_cycles_per_day", 12))
        used = int(self.day.get("cycles", 0))
        if used >= limit:
            return False, f"daily cycle limit reached ({used}/{limit})"
        runtime_limit = float(self.cfg.get("max_runtime_seconds_per_cycle", 900))
        if runtime_limit <= 0:
            return False, "invalid runtime budget"
        return True, "ok"

    def remaining_today(self) -> int:
        return max(0, int(self.cfg.get("max_cycles_per_day", 12)) - int(self.day.get("cycles", 0)))

    def record(self, cycle: int, task_id: str | None, status: str, runtime_seconds: float, llm_stats: dict | None = None) -> None:
        llm_stats = llm_stats or {}
        runtime = round(float(runtime_seconds), 3)
        calls = int(llm_stats.get("calls", 0))
        tokens = int(llm_stats.get("total_tokens", 0))
        self.day["cycles"] = int(self.day.get("cycles", 0)) + 1
        self.day["runtime_seconds"] = round(float(self.day.get("runtime_seconds", 0.0)) + runtime, 3)
        self.day["llm_calls"] = int(self.day.get("llm_calls", 0)) + calls
        self.day["llm_tokens"] = int(self.day.get("llm_tokens", 0)) + tokens
        totals = self.usage.setdefault("totals", {"cycles": 0, "runtime_seconds": 0.0, "llm_calls": 0, "llm_tokens": 0})
        totals["cycles"] = int(totals.get("cycles", 0)) + 1
        totals["runtime_seconds"] = round(float(totals.get("runtime_seconds", 0.0)) + runtime, 3)
        totals["llm_calls"] = int(totals.get("llm_calls", 0)) + calls
        totals["llm_tokens"] = int(totals.get("llm_tokens", 0)) + tokens
        history = self.usage.setdefault("history", [])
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
            "llm_fallbacks": int(llm_stats.get("fallbacks", 0)),
            "timestamp": self.now.replace(microsecond=0).isoformat(),
        })
        if len(history) > 60:
            del history[:-60]
        self.usage["limits"] = dict(self.cfg)
        self.usage["updated_at"] = self.now.replace(microsecond=0).isoformat()

    def summary(self) -> dict:
        return {
            "date": self.today,
            "cycles_today": int(self.day.get("cycles", 0)),
            "max_cycles_per_day": int(self.cfg.get("max_cycles_per_day", 12)),
            "remaining_today": self.remaining_today(),
            "runtime_seconds_today": float(self.day.get("runtime_seconds", 0.0)),
            "llm_calls_today": int(self.day.get("llm_calls", 0)),
            "llm_tokens_today": int(self.day.get("llm_tokens", 0)),
            "max_llm_calls_per_cycle": int(self.cfg.get("max_llm_calls_per_cycle", 6)),
            "max_llm_tokens_per_cycle": int(self.cfg.get("max_llm_tokens_per_cycle", 3000)),
            "totals": dict(self.usage.get("totals", {})),
        }
