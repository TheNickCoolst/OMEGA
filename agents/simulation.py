"""Simulation Agent: executes a bounded experiment runner."""
from __future__ import annotations

import resource
import time

from agents.base import BaseAgent, AgentContext
from experiments.registry import get_experiment


class SimulationAgent(BaseAgent):
    role = "simulation"
    description = "Executes experiment code for the selected task and records runtime and memory."

    def execute(self, ctx: AgentContext, task: dict) -> dict:
        name = task.get("experiment")
        fn = get_experiment(name)
        if fn is None:
            raise RuntimeError(f"no executable experiment registered for task {task['id']} (experiment={name!r})")
        start = time.perf_counter()
        result = fn(task, {"cycle": ctx.cycle, "root": str(ctx.root)})
        runtime_s = time.perf_counter() - start
        max_rss_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        limit = float((task.get("resource_limits") or {}).get("max_runtime_seconds", 900))
        if runtime_s > limit:
            raise TimeoutError(f"experiment {name} took {runtime_s:.2f}s, above task limit {limit:.0f}s")
        ctx.log(self.role, f"executed {name} in {runtime_s:.3f}s (max RSS {max_rss_kb} KB)", runtime_s=runtime_s)
        self.remember(ctx, notes=[f"{task['id']}: executed {name} in {runtime_s:.2f}s, max RSS {max_rss_kb} KB"], stats={"runs": 1})
        return {"result": result, "runtime_s": runtime_s, "max_rss_kb": max_rss_kb, "experiment": name}
