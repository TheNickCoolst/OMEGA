"""Director Agent: selects the next task and generates successor prompts."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext
from agents.prompts import build_prompt, write_prompt
from experiments.registry import get_experiment


class DirectorAgent(BaseAgent):
    role = "director"
    description = "Analyses research progress, selects the next task, and generates successor prompts."

    def _completed_ids(self) -> set[str]:
        return {t["id"] for t in self.store.task_queue.get("tasks", []) if t.get("status") == "completed"}

    def _is_executable(self, task: dict, completed: set[str]) -> bool:
        if task.get("status") != "pending":
            return False
        if get_experiment(task.get("experiment")) is None:
            return False
        deps = task.get("dependencies") or []
        return all(dep in completed for dep in deps)

    def select_task(self, task_id: str | None = None, mode: str = "auto") -> dict | None:
        tasks = self.store.task_queue.get("tasks", [])
        completed = self._completed_ids()
        if task_id:
            for task in tasks:
                if task["id"] != task_id:
                    continue
                if get_experiment(task.get("experiment")) is None:
                    return None
                if task.get("status") == "completed":
                    raise ValueError(f"task {task_id} is already completed; add a new task to repeat it")
                if not all(dep in completed for dep in (task.get("dependencies") or [])):
                    raise ValueError(f"task {task_id} has unfinished dependencies")
                task["status"] = "pending"
                return task
            raise ValueError(f"unknown task id: {task_id}")
        if mode == "planning":
            return None
        candidates = [t for t in tasks if self._is_executable(t, completed)]
        if not candidates:
            return None
        return sorted(candidates, key=lambda t: (int(t.get("priority", 999)), t["id"]))[0]

    def next_task(self) -> tuple[dict | None, str | None]:
        """Return (task, kind): executable pending task first, then proposed tasks."""
        tasks = self.store.task_queue.get("tasks", [])
        completed = self._completed_ids()
        executable = [t for t in tasks if self._is_executable(t, completed)]
        if executable:
            return sorted(executable, key=lambda t: (int(t.get("priority", 999)), t["id"]))[0], "executable"
        proposed = [t for t in tasks if t.get("status") == "proposed"]
        if proposed:
            return sorted(proposed, key=lambda t: (int(t.get("priority", 999)), t["id"]))[0], "implementation"
        return None, None

    def run(self, ctx: AgentContext, mode: str = "auto", task_id: str | None = None) -> dict | None:
        task = self.select_task(task_id=task_id, mode=mode)
        choice = f"{task['id']} ({task['title']})" if task else "no executable task (planning/idle)"
        ctx.log(self.role, f"selected {choice}")
        self.remember(ctx, notes=[f"selected {choice}"], stats={"decisions": 1})
        return task

    def generate_next_prompt(self, ctx: AgentContext, planning_cycle: int | None = None) -> tuple[dict | None, str | None, str | None]:
        task, kind = self.next_task()
        if task is None:
            return None, None, None
        cycle_for_prompt = planning_cycle if planning_cycle is not None else ctx.cycle
        path = write_prompt(ctx.root, task, self.store, cycle_for_prompt, kind=kind)
        prompt_text = build_prompt(task, self.store, cycle_for_prompt, kind=kind)
        self.store.save_next_prompt(prompt_text)
        task["prompt_generated"] = True
        task["prompt_path"] = str(path.relative_to(ctx.root))
        task["prompt_kind"] = kind
        self.store.research_state["next_prompt_path"] = task["prompt_path"]
        ctx.log(self.role, f"generated prompt {task['prompt_path']} for {task['id']} ({kind})")
        return task, kind, str(path)
