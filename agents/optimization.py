"""Optimization Agent: profiles runtime and memory against budget targets."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext


class OptimizationAgent(BaseAgent):
    role = "optimization"
    description = "Improves algorithms, memory use and speed within the zero-cost budget."

    def run(self, ctx: AgentContext, metrics: dict) -> dict:
        runtime_s = float(metrics.get("runtime_s", 0.0))
        max_rss_kb = int(metrics.get("max_rss_kb", 0))
        max_runtime = float((ctx.config.get("budget") or {}).get("max_runtime_seconds_per_cycle", 900))
        notes = []
        suggestions = []
        if runtime_s > 0.5 * max_runtime:
            notes.append(f"runtime {runtime_s:.2f}s is above half of the cycle limit {max_runtime:.0f}s")
            suggestions.append("reduce grid sizes or Monte Carlo samples; keep convergence checks at two resolutions")
        if max_rss_kb > 1_500_000:
            notes.append(f"max RSS {max_rss_kb} KB exceeds 1.5 GB")
            suggestions.append("avoid dense N x N matrices above N=3000; use sparse or Lanczos methods")
        if not notes:
            notes.append(f"within targets: runtime {runtime_s:.2f}s, max RSS {max_rss_kb} KB")
        ctx.log(self.role, "; ".join(notes))
        self.remember(ctx, notes=[f"{metrics.get('task_id', 'cycle')}: " + "; ".join(notes)], stats={"profiles": 1})
        return {"runtime_s": runtime_s, "max_rss_kb": max_rss_kb, "notes": notes, "suggestions": suggestions}
