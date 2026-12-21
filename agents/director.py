"""Director Agent: selects the next task and generates successor prompts."""
from __future__ import annotations

from agents.base import BaseAgent, AgentContext
from agents.prompts import build_prompt, write_prompt
from experiments.registry import get_experiment


def _safe_int(value, default: int = 999) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


class DirectorAgent(BaseAgent):
    role = "director"
    description = "Analyses research progress, selects the next task, and generates successor prompts."

    def _tasks(self) -> list[dict]:
        queue = self.store.task_queue if isinstance(self.store.task_queue, dict) else {}
        raw = queue.get("tasks")
        if not isinstance(raw, list):
            return []
        return [task for task in raw if isinstance(task, dict) and isinstance(task.get("id"), str) and task["id"]]

    def _completed_ids(self) -> set[str]:
        return {t["id"] for t in self._tasks() if t.get("status") == "completed"}

    @staticmethod
    def _dependencies(task: dict) -> list:
        deps = task.get("dependencies")
        if not isinstance(deps, (list, tuple)):
            return []
        return list(deps)

    def _is_executable(self, task: dict, completed: set[str]) -> bool:
        if task.get("status") != "pending":
            return False
        if get_experiment(task.get("experiment")) is None:
            return False
        deps = self._dependencies(task)
        return all(isinstance(dep, str) and dep in completed for dep in deps)

    def select_task(self, task_id: str | None = None, mode: str = "auto") -> dict | None:
        tasks = self._tasks()
        completed = self._completed_ids()
        if task_id:
            for task in tasks:
                if task["id"] != task_id:
                    continue
                if get_experiment(task.get("experiment")) is None:
                    return None
                if task.get("status") == "completed":
                    raise ValueError(f"task {task_id} is already completed; add a new task to repeat it")
                if not all(isinstance(dep, str) and dep in completed for dep in self._dependencies(task)):
                    raise ValueError(f"task {task_id} has unfinished dependencies")
                task["status"] = "pending"
                return task
            raise ValueError(f"unknown task id: {task_id}")
        if mode == "planning":
            return None
        candidates = [t for t in tasks if self._is_executable(t, completed)]
        if not candidates:
            return None
        return sorted(candidates, key=lambda t: (_safe_int(t.get("priority", 999), 999), t["id"]))[0]

    def next_task(self) -> tuple[dict | None, str | None]:
        """Return (task, kind): executable pending task first, then proposed tasks."""
        tasks = self._tasks()
        completed = self._completed_ids()
        executable = [t for t in tasks if self._is_executable(t, completed)]
        if executable:
            return sorted(executable, key=lambda t: (_safe_int(t.get("priority", 999), 999), t["id"]))[0], "executable"
        proposed = [t for t in tasks if t.get("status") == "proposed"]
        if proposed:
            return sorted(proposed, key=lambda t: (_safe_int(t.get("priority", 999), 999), t["id"]))[0], "implementation"
        return None, None

    def run(self, ctx: AgentContext, mode: str = "auto", task_id: str | None = None) -> dict | None:
        task = self.select_task(task_id=task_id, mode=mode)
        choice = f"{task['id']} ({task.get('title', '')})" if task else "no executable task (planning/idle)"
        ctx.log(self.role, f"selected {choice}")
        self.remember(ctx, notes=[f"selected {choice}"], stats={"decisions": 1})
        return task

    def generate_next_prompt(self, ctx: AgentContext, planning_cycle: int | None = None) -> tuple[dict | None, str | None, str | None]:
        task, kind = self.next_task()
        if task is None:
            return None, None, None
        cycle_for_prompt = planning_cycle if planning_cycle is not None else ctx.cycle
        prompt_task = dict(task)
        prompt_task["id"] = str(task["id"])
        raw_title = task.get("title")
        prompt_task["title"] = raw_title if isinstance(raw_title, str) and raw_title else "Untitled task"
        path = write_prompt(ctx.root, prompt_task, self.store, cycle_for_prompt, kind=kind)
        prompt_text = build_prompt(prompt_task, self.store, cycle_for_prompt, kind=kind)
        self.store.save_next_prompt(prompt_text)
        task["prompt_generated"] = True
        task["prompt_path"] = str(path.relative_to(ctx.root))
        task["prompt_kind"] = kind
        if isinstance(self.store.research_state, dict):
            self.store.research_state["next_prompt_path"] = task["prompt_path"]
        ctx.log(self.role, f"generated prompt {task['prompt_path']} for {task['id']} ({kind})")
        return task, kind, str(path)
