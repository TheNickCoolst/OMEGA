"""The autonomous research cycle.

run_cycle(root, ...) loads memory, checks the daily budget, lets the Director
pick one task, runs the ten-role deterministic agent pipeline, and archives the
result. It never touches git or the network; publishing is done by trusted
scripts in the workflow after the research job finishes.
"""
from __future__ import annotations

import os
import time
import traceback
from datetime import datetime
from pathlib import Path

from agents.archivist import ArchivistAgent
from agents.base import AgentContext
from agents.critic import CriticAgent
from agents.director import DirectorAgent
from agents.discovery import DiscoveryAgent
from agents.infrastructure import InfrastructureAgent
from agents.mathematics import MathematicsAgent
from agents.optimization import OptimizationAgent
from agents.prompts import build_prompt, prompt_path, write_prompt
from agents.simulation import SimulationAgent
from agents.theoretical_physics import TheoreticalPhysicsAgent
from agents.verification import VerificationAgent
from models.runtime import get_backend
from orchestrator.budget import Budget
from orchestrator.state import MemoryStore, load_json, safe_path


def _task_int(value, default: int = 999) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _planning_cycle(ctx: AgentContext, budget: Budget, start: float) -> dict:
    root = ctx.root
    queue = ctx.store.task_queue if isinstance(ctx.store.task_queue, dict) else {}
    tasks = [t for t in queue.get("tasks", []) if isinstance(t, dict)] if isinstance(queue.get("tasks"), list) else []
    proposed = sorted(
        [t for t in tasks if t.get("status") == "proposed" and isinstance(t.get("id"), str)],
        key=lambda t: (_task_int(t.get("priority", 999)), t["id"]),
    )
    def _has_prompt(task: dict) -> bool:
        raw = task.get("prompt_path")
        if not task.get("prompt_generated") or not isinstance(raw, str) or not raw.strip():
            return False
        rel = Path(raw)
        if rel.is_absolute():
            return False
        try:
            target = safe_path(root, root / rel)
        except ValueError:
            return False
        return target.is_file()

    missing = [t for t in proposed if not _has_prompt(t)]
    if not missing:
        return {
            "status": "idle",
            "cycle": int(ctx.store.research_state.get("cycle", 0)),
            "reason": "no executable pending task and all proposed tasks already have implementation prompts",
        }
    # Regenerate the primary proposed prompt together with the missing ones so that
    # the target cycle in memory/next_prompt.md matches the file on disk.
    to_write = list(missing)
    if proposed and proposed[0] not in to_write:
        to_write.insert(0, proposed[0])
    written = []
    for task in to_write:
        planned = prompt_path(root, task)
        try:
            safe_path(root, planned)
        except ValueError as exc:
            raise ValueError(f"unsafe prompt path for task {task.get('id')!r}: {exc}") from exc
        if planned.exists() and not planned.is_file():
            raise ValueError(f"prompt path is not a regular file: {planned.relative_to(root)}")
        path = write_prompt(root, task, ctx.store, ctx.cycle + 1, kind="implementation")
        task["prompt_generated"] = True
        task["prompt_path"] = str(path.relative_to(root))
        task["prompt_kind"] = "implementation"
        written.append({"id": task["id"], "title": task["title"], "kind": "implementation", "path": task["prompt_path"]})
    archivist = ArchivistAgent(ctx.store, ctx.config)
    runtime_s = time.perf_counter() - start
    archived = archivist.archive_planning(ctx, written, runtime_s)
    return {
        "status": "planning",
        "cycle": ctx.cycle,
        "task_id": None,
        "prompts_written": written,
        **archived,
        "runtime_s": round(runtime_s, 3),
        "llm": ctx.llm.stats(),
    }


def run_cycle(
    root: str | Path,
    mode: str = "auto",
    task_id: str | None = None,
    force_budget: bool = False,
    llm=None,
    now: datetime | None = None,
) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    config_path = root / "config" / "omega.json"
    try:
        safe_path(root, config_path)
    except ValueError as exc:
        raise ValueError(f"unsafe config path: {exc}") from exc
    try:
        config = load_json(config_path)
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read config/omega.json: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("config/omega.json must contain a JSON object")
    store = MemoryStore(root).load()
    for attr in ("research_state", "task_queue", "failed_approaches", "verified_results", "checkpoint", "resource_usage", "agent_memory"):
        if not isinstance(getattr(store, attr), dict):
            raise ValueError(f"memory file for {attr} must contain a JSON object")
    current_cycle = _task_int(store.research_state.get("cycle", 0), 0)
    next_cycle = current_cycle + 1
    budget = Budget(store.resource_usage, config.get("budget", {}), now=now)
    allowed, reason = budget.can_run()
    if not allowed and not force_budget:
        return {"status": "budget_skipped", "cycle": next_cycle, "reason": reason, "budget": budget.summary()}

    model_mode = os.environ.get("OMEGA_MODEL_MODE") or mode
    backend = llm or get_backend(config, mode=model_mode)
    ctx = AgentContext(root=root, store=store, config=config, cycle=next_cycle, llm=backend, mode=model_mode)
    start = time.perf_counter()

    director = DirectorAgent(store, config)
    task = director.run(ctx, mode=mode, task_id=task_id)
    if task is None:
        return _planning_cycle(ctx, budget, start)

    # task is executable from here on
    mathematics = MathematicsAgent(store, config)
    discovery = DiscoveryAgent(store, config)
    simulation = SimulationAgent(store, config)
    physics = TheoreticalPhysicsAgent(store, config)
    verification = VerificationAgent(store, config)
    critic = CriticAgent(store, config)
    optimization = OptimizationAgent(store, config)
    infrastructure = InfrastructureAgent(store, config)
    archivist = ArchivistAgent(store, config)

    try:
        task["status"] = "in_progress"
        task["started_at"] = datetime.now(__import__("datetime").timezone.utc).replace(microsecond=0).isoformat()
        formulation = mathematics.run(ctx, task)
        discovery_draft = discovery.propose(ctx, task)
        sim = simulation.execute(ctx, task)
        physics_review = physics.review(ctx, task, sim["result"].get("claims", []))
        verified = verification.verify(ctx, sim["result"].get("claims", []))
        critiqued = critic.audit(ctx, verified["claims"], task)
        metrics = {"runtime_s": time.perf_counter() - start, "max_rss_kb": sim["max_rss_kb"], "task_id": task["id"]}
        opt = optimization.run(ctx, metrics)
        infra = infrastructure.run(ctx)
        runtime_s = time.perf_counter() - start
        archived = archivist.archive(
            ctx, task, sim, formulation, discovery_draft, physics_review, verified, critiqued, opt, infra, runtime_s
        )
        return {
            "status": "completed",
            "cycle": next_cycle,
            "task_id": task["id"],
            "title": task["title"],
            "claims": archived["claims"],
            "report_path": archived["report_path"],
            "theory_path": archived["theory_path"],
            "next_task_id": archived["next_task_id"],
            "next_prompt_path": archived["next_prompt_path"],
            "runtime_s": round(runtime_s, 3),
            "llm": ctx.llm.stats(),
            "critic_issues": archived["critic"].get("total_issues", 0),
            "infrastructure_issues": infra.get("issues", []),
        }
    except Exception:  # noqa: BLE001 - failures are archived and do not kill the loop
        error_text = traceback.format_exc()
        runtime_s = time.perf_counter() - start
        archived = archivist.archive_failure(ctx, task, error_text, runtime_s)
        return {
            "status": "failed",
            "cycle": next_cycle,
            "task_id": task.get("id"),
            "title": task.get("title"),
            "error": error_text.strip().splitlines()[-1] if error_text.strip() else "unknown error",
            "report_path": archived["report_path"],
            "next_task_id": archived["next_task_id"],
            "next_prompt_path": archived["next_prompt_path"],
            "runtime_s": round(runtime_s, 3),
            "llm": ctx.llm.stats(),
        }
