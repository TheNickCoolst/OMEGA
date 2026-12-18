"""Mathematics Agent: formulation review before simulation."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext


class MathematicsAgent(BaseAgent):
    role = "mathematics"
    description = "Develops mathematical structures, equations, theorems and proof approaches."

    def run(self, ctx: AgentContext, task: dict) -> dict:
        equations = [str(e) for e in (task.get("equations") or []) if str(e).strip()]
        methods = [str(m) for m in (task.get("verification_methods") or []) if str(m).strip()]
        issues = []
        if not task.get("objective"):
            issues.append("missing objective")
        if not equations:
            issues.append("no equations stated")
        if len(methods) < 2:
            issues.append("fewer than two verification methods")
        if not task.get("hypothesis_ids"):
            issues.append("no hypothesis id linked")
        formulation = {
            "task_id": task["id"],
            "equations": equations,
            "verification_methods": methods,
            "issues": issues,
            "proof_obligations": [
                "Every exact identity must simplify to zero symbolically or be proved by Z3/Lean.",
                "Every numerical statement must report tolerances, convergence and seeds.",
            ],
        }
        ctx.log(self.role, f"reviewed formulation of {task['id']}: {len(equations)} equations, {len(methods)} methods, {len(issues)} issues", issues=issues)
        self.remember(ctx, notes=[f"{task['id']}: {len(equations)} equations, {len(methods)} methods, issues={len(issues)}"], stats={"formulations": 1})
        return formulation
