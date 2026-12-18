"""Shared agent context and base class."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class AgentContext:
    root: Path
    store: Any
    config: dict
    cycle: int
    llm: Any
    mode: str = "auto"
    started_at: float = field(default_factory=time.perf_counter)
    logs: list = field(default_factory=list)

    def log(self, role: str, message: str, **data) -> None:
        self.logs.append({"role": role, "cycle": self.cycle, "message": message, **({"data": data} if data else {})})


class BaseAgent:
    role = "base"
    description = ""

    def __init__(self, store, config):
        self.store = store
        self.config = config

    def remember(self, ctx: AgentContext, notes: list[str] | None = None, stats: dict | None = None) -> None:
        self.store.update_agent_memory(self.role, ctx.cycle, notes=notes, stats=stats)
