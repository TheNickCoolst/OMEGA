"""Archivist Agent: writes reports, memory, hypotheses, failures, theories and checkpoints."""
from __future__ import annotations

import json
import re
import traceback
from pathlib import Path

from agents.base import BaseAgent, AgentContext
from agents.director import DirectorAgent
from agents.prompts import build_prompt, slugify
from mathematics.status import utc_now
from orchestrator.budget import Budget
from orchestrator.checkpoint import build_checkpoint
from orchestrator.state import bounded_append, load_json, save_json_atomic, save_text_atomic


def _rel(root: Path, path: Path) -> str:
    return str(Path(path).resolve().relative_to(Path(root).resolve()))


def _cell(value, limit: int = 180) -> str:
    text = str(value).replace("|", "\\|").replace("\n", " ").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


class ArchivistAgent(BaseAgent):
    role = "archivist"
    description = "Documents insights, failures, decisions, reports and open questions; maintains persistent memory."

    # ---------- shared helpers ----------

    def _merge_verified_results(self, claims: list[dict], now: str) -> None:
        current = self.store.verified_results if isinstance(self.store.verified_results, dict) else {}
        raw_claims = current.get("claims", [])
        if not isinstance(raw_claims, list):
            raw_claims = []
        registry = {
            c["id"]: c for c in raw_claims
            if isinstance(c, dict) and isinstance(c.get("id"), str) and c["id"]
        }
        for claim in claims:
            if isinstance(claim, dict) and isinstance(claim.get("id"), str) and claim["id"]:
                registry[claim["id"]] = claim
        self.store.verified_results = {
            "schema_version": 1,
            "updated_at": now,
            "claims": [registry[k] for k in sorted(registry)],
        }

    def _merge_hypotheses(self, ctx: AgentContext, result: dict, claims_by_id: dict, now: str) -> dict:
        path = ctx.root / "hypotheses" / "registry.json"
        default_registry = {"schema_version": 1, "hypotheses": []}
        try:
            registry = load_json(path, default_registry)
        except (OSError, ValueError):
            registry = default_registry
        if not isinstance(registry, dict):
            registry = default_registry
        raw_hypotheses = registry.get("hypotheses", [])
        if not isinstance(raw_hypotheses, list):
            raw_hypotheses = []
        by_id = {
            h["id"]: h for h in raw_hypotheses
            if isinstance(h, dict) and isinstance(h.get("id"), str) and h["id"]
        }
        try:
            program = load_json(ctx.root / "config" / "research_program.json", {})
        except (OSError, ValueError):
            program = {}
        if not isinstance(program, dict):
            program = {}
        open_hypotheses = program.get("open_hypotheses", [])
        if not isinstance(open_hypotheses, list):
            open_hypotheses = []
        for h in open_hypotheses:
            if not isinstance(h, dict) or not isinstance(h.get("id"), str) or not h["id"]:
                continue
            if h["id"] not in by_id:
                by_id[h["id"]] = {
                    "id": h["id"],
                    "title": h.get("title", ""),
                    "statement": h.get("statement", ""),
                    "status": h.get("status", "HYPOTHESIS"),
                    "claim_id": None,
                    "task_id": None,
                    "cycle": 0,
                    "notes": h.get("notes", ""),
                    "updated_at": now,
                }
        result_hypotheses = result.get("hypotheses", [])
        if not isinstance(result_hypotheses, list):
            result_hypotheses = []
        for h in result_hypotheses:
            if not isinstance(h, dict) or not isinstance(h.get("id"), str) or not h["id"]:
                continue
            claim_id = h.get("claim_id")
            claim = claims_by_id.get(claim_id) if isinstance(claim_id, str) else None
            by_id[h["id"]] = {
                "id": h["id"],
                "title": h.get("title", ""),
                "statement": h.get("statement", ""),
                "status": claim["status"] if claim else "HYPOTHESIS",
                "claim_id": claim_id,
                "task_id": claim.get("task_id") if claim else None,
                "cycle": ctx.cycle,
                "notes": h.get("notes", ""),
                "reproducibility_hash": claim.get("reproducibility_hash") if claim else None,
                "updated_at": now,
            }
        registry["hypotheses"] = [by_id[k] for k in sorted(by_id)]
        registry["updated_at"] = now
        save_json_atomic(path, registry)
        return registry

    def _merge_failures(self, ctx: AgentContext, result: dict, claims: list[dict], now: str, task_id: str | None) -> list[dict]:
        if not isinstance(self.store.failed_approaches, dict):
            self.store.failed_approaches = {}
        store = self.store.failed_approaches
        approaches = store.get("approaches")
        if not isinstance(approaches, list):
            approaches = []
            store["approaches"] = approaches
        ids = {a.get("id") for a in approaches if isinstance(a, dict)}

        def _add(entry: dict) -> None:
            if entry.get("id") in ids:
                return
            ids.add(entry.get("id"))
            bounded_append(approaches, entry, max_len=200)
            fid = entry.get("id", "F-unknown")
            fpath = ctx.root / "failures" / f"{fid}-{slugify(entry.get('title', 'failure'))}.md"
            body = (
                f"# {fid} - {entry.get('title', 'Failed approach')}\n\n"
                f"- Status: **{entry.get('status', 'FAILED')}**\n"
                f"- Task: {entry.get('task_id', 'n/a')}\n"
                f"- Claim: {entry.get('claim_id', 'n/a')}\n"
                f"- Cycle: {entry.get('cycle', ctx.cycle)}\n"
                f"- Recorded: {entry.get('added_at', now)}\n\n"
                "## What was tried\n\n"
                f"{entry.get('description', '')}\n\n"
                "## Why it failed or was refuted\n\n"
                f"{entry.get('reason', '')}\n\n"
                "## Consequence for future work\n\n"
                "Do not repeat this approach without a genuinely new idea. Check `memory/failed_approaches.json` first.\n"
            )
            save_text_atomic(fpath, body)

        for entry in result.get("failed_approaches", []):
            item = dict(entry)
            item.setdefault("id", f"F-{item.get('title', 'approach')[:24].replace(' ', '-').upper()}")
            item.setdefault("status", "FAILED")
            item.setdefault("task_id", task_id)
            item["cycle"] = ctx.cycle
            item["added_at"] = now
            _add(item)
        for claim in claims:
            if claim.get("status") != "REFUTED":
                continue
            if any(a.get("claim_id") == claim["id"] for a in approaches):
                continue
            _add({
                "id": f"F-{claim['id']}",
                "title": f"Refuted claim {claim['id']}: {claim.get('title', '')}",
                "description": claim.get("statement", ""),
                "reason": claim.get("notes", "Refuted by verification."),
                "status": "REFUTED",
                "task_id": claim.get("task_id"),
                "claim_id": claim["id"],
                "cycle": ctx.cycle,
                "added_at": now,
            })
        store["updated_at"] = now
        return approaches

    def _refresh_open_questions(self, state: dict, ideas: list[str], proposed: list[str]) -> None:
        """Keep foundational questions and current proposed tasks; drop completed task entries."""
        completed = {
            t["id"] for t in self.store.task_queue.get("tasks", []) if t.get("status") == "completed"
        }

        def _stale(question: str) -> bool:
            if question.startswith(("Implement and run T-", "Implement T-", "Execute T-")):
                return True
            return any(ref in completed for ref in re.findall(r"T-\d{3}", question))

        base = [q for q in (state.get("open_questions") or []) if not _stale(q)]
        state["open_questions"] = list(dict.fromkeys(base + list(ideas) + list(proposed)))[:12]

    def _write_theory(self, ctx: AgentContext, result: dict, claims: list[dict], now: str) -> str | None:
        theory = result.get("theory")
        if not theory:
            return None
        tid = theory.get("id", "T-???")
        path = ctx.root / "theories" / f"{tid}-{slugify(theory.get('title', 'theory'))}.md"
        header = (
            f"<!-- Generated by PROJECT OMEGA cycle {ctx.cycle} on {now}. Status reflects the claims below. -->\n"
            f"# {tid} - {theory.get('title', 'Theory note')}\n\n"
            f"Cycle: {ctx.cycle} | Task: {claims[0].get('task_id') if claims else 'n/a'} | Claims: "
            + ", ".join(f"{c['id']}={c['status']}" for c in claims)
            + "\n\n"
        )
        body = theory.get("markdown", "")
        body_lines = body.splitlines()
        if body_lines and body_lines[0].startswith("# "):
            body = "\n".join(body_lines[1:]).lstrip("\n")
        save_text_atomic(path, header + body)
        return _rel(ctx.root, path)

    def _report_path(self, ctx: AgentContext) -> Path:
        return ctx.root / "reports" / f"cycle-{ctx.cycle:04d}.md"

    def _render_claims(self, claims: list[dict]) -> str:
        lines = ["| Claim | Status | Scope | Hash |", "| --- | --- | --- | --- |"]
        for c in claims:
            lines.append(
                f"| {c['id']}: {_cell(c.get('title', ''), 80)} | **{c['status']}** | {_cell(c.get('scope', ''), 110)} | `{c.get('reproducibility_hash', '')[:16]}` |"
            )
        lines.append("")
        for c in claims:
            lines += [
                f"### {c['id']} - {c.get('title', '')}",
                "",
                f"**Status:** {c['status']}",
                "",
                f"**Statement:** {c.get('statement', '')}",
                "",
                "**Assumptions:** " + ("; ".join(c.get("assumptions", [])) or "none listed"),
                "",
                f"**Scope:** {c.get('scope', '')}",
                "",
                f"**Engine reason:** {c.get('notes', '')}",
                "",
                "| Check | Kind | Passed | Detail |",
                "| --- | --- | --- | --- |",
            ]
            for e in c.get("evidence", []):
                lines.append(
                    f"| {_cell(e.get('name', ''), 60)} | {e.get('kind', '')} | {'yes' if e.get('passed') else 'NO'}{' (refutes)' if e.get('refutes') else ''} | {_cell(e.get('detail', ''), 220)} |"
                )
            lines += [
                "",
                f"**Reproducibility hash:** `{c.get('reproducibility_hash', '')}`",
                "",
            ]
        return "\n".join(lines)

    # ---------- completed cycle ----------

    def archive(
        self,
        ctx: AgentContext,
        task: dict,
        simulation: dict,
        formulation: dict,
        discovery: dict,
        physics_review: dict,
        verification: dict,
        critic: dict,
        optimization: dict,
        infrastructure: dict,
        runtime_s: float,
    ) -> dict:
        now = utc_now()
        result = simulation["result"]
        claims_obj = critic["claims"]
        claims = [c.to_dict() for c in claims_obj]
        claims_by_id = {c["id"]: c for c in claims}

        self._merge_verified_results(claims, now)
        self._merge_hypotheses(ctx, result, claims_by_id, now)
        self._merge_failures(ctx, result, claims, now, task["id"])
        theory_path = self._write_theory(ctx, result, claims, now)

        task["status"] = "completed"
        task["completed_at"] = now
        task["completed_cycle"] = ctx.cycle
        task["claim_ids"] = [c["id"] for c in claims]
        task["summary"] = ", ".join(f"{c['id']}={c['status']}" for c in claims)
        task.pop("last_error", None)
        self.store.task_queue["updated_at"] = now

        budget = Budget(self.store.resource_usage, ctx.config["budget"])
        llm_stats = ctx.llm.stats()
        budget.record(ctx.cycle, task["id"], "completed", runtime_s, llm_stats)

        director = DirectorAgent(self.store, ctx.config)
        next_task, next_kind = director.next_task()

        report_path = self._report_path(ctx)
        report_rel = _rel(ctx.root, report_path)

        state = self.store.research_state
        state["cycle"] = ctx.cycle
        state["status"] = "active"
        state["updated_at"] = now
        state["last_successful_verification"] = now
        state["last_cycle"] = {
            "cycle": ctx.cycle,
            "task_id": task["id"],
            "title": task["title"],
            "status": "completed",
            "completed_at": now,
            "report": report_rel,
            "claims": {c["id"]: c["status"] for c in claims},
            "runtime_seconds": round(runtime_s, 3),
            "next_task_id": next_task["id"] if next_task else None,
        }
        state["next_task_id"] = next_task["id"] if next_task else None
        state["current_focus"] = (
            f"Implement {next_task['id']}: {next_task['title']}" if next_task and next_kind == "implementation"
            else f"Execute {next_task['id']}: {next_task['title']}" if next_task
            else "No pending task: add a new research task to memory/task_queue.json"
        )
        ideas = list(result.get("next_ideas", []))
        proposed = [f"Implement and run {t['id']}: {t['title']}" for t in self.store.task_queue.get("tasks", []) if t.get("status") == "proposed"]
        self._refresh_open_questions(state, ideas, proposed)
        state["last_discovery_backend"] = discovery.get("backend")

        next_task, next_kind, next_prompt_path = director.generate_next_prompt(ctx, planning_cycle=ctx.cycle + 1)
        next_prompt_rel = _rel(ctx.root, Path(next_prompt_path)) if next_prompt_path else None
        state["next_prompt_path"] = next_prompt_rel

        self.store.checkpoint = build_checkpoint(
            self.store,
            "completed",
            task["id"],
            next_task,
            next_prompt_rel,
            report_rel,
            extra={
                "claims": {c["id"]: c["status"] for c in claims},
                "theory_note": theory_path,
                "runtime_seconds": round(runtime_s, 3),
                "discovery_backend": discovery.get("backend"),
                "infrastructure_issues": infrastructure.get("issues", []),
                "budget_remaining_today": budget.remaining_today(),
            },
        )

        report = self._render_report(
            ctx, task, claims, formulation, discovery, physics_review, verification,
            critic, optimization, infrastructure, simulation, runtime_s, llm_stats, budget,
            theory_path, next_task, next_kind, next_prompt_rel, result,
        )
        save_text_atomic(report_path, report)

        self.remember(
            ctx,
            notes=[f"archived cycle {ctx.cycle} task {task['id']}: {len(claims)} claims; next {next_task['id'] if next_task else None}"],
            stats={"reports": 1, "last_archived_cycle": ctx.cycle},
        )
        self.store.update_agent_memory("director", ctx.cycle, notes=[f"next task {next_task['id'] if next_task else None} ({next_kind})"])
        self.store.save()
        return {
            "report_path": report_rel,
            "theory_path": theory_path,
            "next_task_id": next_task["id"] if next_task else None,
            "next_prompt_path": next_prompt_rel,
            "claims": {c["id"]: c["status"] for c in claims},
            "critic": critic["report"],
        }

    def _render_report(
        self, ctx, task, claims, formulation, discovery, physics_review, verification,
        critic, optimization, infrastructure, simulation, runtime_s, llm_stats, budget,
        theory_path, next_task, next_kind, next_prompt_rel, result,
    ) -> str:
        claims_md = self._render_claims(claims)
        failed = result.get("failed_approaches", [])
        failed_md = "\n".join(f"- {f.get('id')} **{f.get('status', 'FAILED')}**: {f.get('title')} - {f.get('reason')}" for f in failed) or "- None in this cycle."
        ideas_md = "\n".join(f"- {i}" for i in (result.get("next_ideas") or [])) or "- See task queue for proposed follow-up tasks."
        infra_issues = infrastructure.get("issues") or []
        return f"""# Research Cycle {ctx.cycle:04d} - {task['id']}: {task['title']}

- Date (UTC): {utc_now()}
- Task: {task['id']} (priority {task.get('priority')})
- Status: **completed**
- Runtime: {runtime_s:.3f} s
- Model backend: {llm_stats.get('backend')} ({llm_stats.get('model')}); calls={llm_stats.get('calls')}, tokens={llm_stats.get('total_tokens')}, fallbacks={llm_stats.get('fallbacks')}
- Report files: theory {theory_path or 'n/a'}; dashboard data rebuilt separately
- Next task: {next_task['id'] + ' - ' + next_task['title'] if next_task else 'none'} ({next_kind}); prompt: `{next_prompt_rel}`

## Objective

{task.get('objective', '')}

## Equations

{chr(10).join(f'- {e}' for e in (task.get('equations') or []))}

## Claims and verification evidence

{claims_md}

## Critic audit

- Total issues: {critic['report'].get('total_issues')}
- Refuted claims: {', '.join(critic['report'].get('refutations', [])) or 'none'}

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
""" + "\n".join(
            f"| {cid} | {info['status_before']} | {info['status_after']} | {_cell('; '.join(info['issues']) or 'none', 200)} |"
            for cid, info in critic["report"].get("claims", {}).items()
        ) + f"""

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: {discovery.get('backend')} | Model: {discovery.get('model')} | Latency: {discovery.get('latency_s', 0):.3f} s | Tokens: {discovery.get('prompt_tokens', 0) + discovery.get('completion_tokens', 0)}
- Status: not a scientific claim; drafts only.

```text
{discovery.get('text', '')}
```

## Mathematics formulation review

- Equations: {len(formulation.get('equations', []))}
- Verification methods: {len(formulation.get('verification_methods', []))}
- Issues: {formulation.get('issues') or 'none'}

## Theoretical Physics review

- Claims checked: {physics_review.get('claims_checked')}
- Issues: {physics_review.get('issues') or 'none'}

## Property-based checks (engine core)

- Passed: {verification.get('property_checks', {}).get('passed')}

## Optimization profile

- Runtime: {optimization.get('runtime_s'):.3f} s; max RSS: {optimization.get('max_rss_kb')} KB
- Notes: {'; '.join(optimization.get('notes', []))}
- Suggestions: {'; '.join(optimization.get('suggestions', [])) or 'none'}

## Infrastructure check

- Workflows present: {', '.join(infrastructure.get('workflows_present', [])) or 'none'}
- Issues: {infra_issues or 'none'}

## Failed approaches recorded in this cycle

{failed_md}

## Next ideas and open questions

{ideas_md}

## Resource usage

- Daily cycles: {budget.day.get('cycles')}/{budget.cfg.get('max_cycles_per_day')} (remaining today: {budget.remaining_today()})
- Runtime today: {budget.day.get('runtime_seconds'):.3f} s
- LLM calls/tokens today: {budget.day.get('llm_calls')}/{budget.day.get('llm_tokens')}

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id {task['id']}
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
"""

    # ---------- planning cycle ----------

    def archive_planning(self, ctx: AgentContext, prompts_written: list[dict], runtime_s: float, reason: str = "") -> dict:
        now = utc_now()
        proposed = sorted(
            [t for t in self.store.task_queue.get("tasks", []) if t.get("status") == "proposed"],
            key=lambda t: (int(t.get("priority", 999)), t["id"]),
        )
        primary = proposed[0] if proposed else None
        if primary:
            pfile = ctx.root / str(primary.get("prompt_path") or "")
            if primary.get("prompt_path") and pfile.exists():
                self.store.save_next_prompt(pfile.read_text(encoding="utf-8"))
            else:
                self.store.save_next_prompt(build_prompt(primary, self.store, ctx.cycle + 1, kind="implementation"))
            primary_prompt = primary.get("prompt_path")
        else:
            primary_prompt = None
        budget = Budget(self.store.resource_usage, ctx.config["budget"])
        llm_stats = ctx.llm.stats()
        budget.record(ctx.cycle, primary["id"] if primary else None, "planning", runtime_s, llm_stats)
        report_path = self._report_path(ctx)
        report_rel = _rel(ctx.root, report_path)
        state = self.store.research_state
        state["cycle"] = ctx.cycle
        state["status"] = "active"
        state["updated_at"] = now
        self.store.task_queue["updated_at"] = now
        state["last_cycle"] = {
            "cycle": ctx.cycle,
            "task_id": None,
            "title": "Planning: implementation prompts for proposed tasks",
            "status": "planning",
            "completed_at": now,
            "report": report_rel,
            "claims": {},
            "runtime_seconds": round(runtime_s, 3),
            "next_task_id": primary["id"] if primary else None,
        }
        state["next_task_id"] = primary["id"] if primary else None
        state["current_focus"] = (
            f"Implement {primary['id']}: {primary['title']}" if primary
            else "No pending or proposed task: extend the research program"
        )
        state["next_prompt_path"] = primary_prompt
        self._refresh_open_questions(state, [], [f"Implement {t['id']}: {t['title']}" for t in proposed])
        self.store.checkpoint = build_checkpoint(
            self.store, "planning", None, primary, primary_prompt, report_rel,
            extra={"prompts_written": [p["path"] for p in prompts_written], "runtime_seconds": round(runtime_s, 3), "budget_remaining_today": budget.remaining_today()},
        )
        rows = "\n".join(f"| {p['id']} | {p['title']} | {p['kind']} | `{p['path']}` |" for p in prompts_written) or "| - | none | - | - |"
        report = f"""# Research Cycle {ctx.cycle:04d} - Planning cycle

- Date (UTC): {now}
- Status: **planning** (no new scientific claims)
- Reason: {reason or 'no executable pending task remains in the queue'}
- Runtime: {runtime_s:.3f} s
- Model backend: {llm_stats.get('backend')} ({llm_stats.get('model')}); calls={llm_stats.get('calls')}, tokens={llm_stats.get('total_tokens')}

## What this cycle did

No experiment was executed and no claim was created, changed or upgraded. The Director and
Archivist generated complete implementation prompts for proposed tasks so that a new agent
session can continue without extra instructions.

| Task | Title | Prompt kind | Prompt file |
| --- | --- | --- | --- |
{rows}

## Next task

{primary['id'] + ' - ' + primary['title'] if primary else 'none'}

## Resource usage

- Daily cycles: {budget.day.get('cycles')}/{budget.cfg.get('max_cycles_per_day')} (remaining today: {budget.remaining_today()})
- Runtime today: {budget.day.get('runtime_seconds'):.3f} s

## Honest status

Planning is not research progress. The value of this cycle is a precise, checkable handoff.
"""
        save_text_atomic(report_path, report)
        self.remember(ctx, notes=[f"planning cycle {ctx.cycle}: wrote {len(prompts_written)} prompts"], stats={"planning_cycles": 1})
        self.store.update_agent_memory("director", ctx.cycle, notes=[f"planning cycle: {len(prompts_written)} prompts; next {primary['id'] if primary else None}"])
        self.store.save()
        return {"report_path": report_rel, "next_task_id": primary["id"] if primary else None, "next_prompt_path": primary_prompt, "prompts_written": prompts_written}

    # ---------- failed cycle ----------

    def archive_failure(self, ctx: AgentContext, task: dict | None, error_text: str, runtime_s: float) -> dict:
        now = utc_now()
        error_line = error_text.strip().splitlines()[-1] if error_text.strip() else "unknown error"
        failed_id = f"F-ERR-{task['id'] if task else 'CYCLE'}-{ctx.cycle}"
        approaches = self.store.failed_approaches.setdefault("approaches", [])
        bounded_append(approaches, {
            "id": failed_id,
            "title": f"Cycle {ctx.cycle} failure" + (f" in {task['id']}" if task else ""),
            "description": error_line[:500],
            "reason": "Runtime exception. See the cycle report for the traceback. The task remains queued or is blocked after repeated failures.",
            "status": "ERROR",
            "task_id": task["id"] if task else None,
            "claim_id": None,
            "cycle": ctx.cycle,
            "added_at": now,
        }, max_len=200)
        self.store.failed_approaches["updated_at"] = now
        if task is not None:
            task["attempts"] = int(task.get("attempts", 0)) + 1
            task["last_error"] = error_line[:300]
            task["status"] = "pending" if task["attempts"] < 3 else "blocked"
        budget = Budget(self.store.resource_usage, ctx.config["budget"])
        llm_stats = ctx.llm.stats()
        budget.record(ctx.cycle, task["id"] if task else None, "failed", runtime_s, llm_stats)
        director = DirectorAgent(self.store, ctx.config)
        next_task, next_kind, next_prompt_path = director.generate_next_prompt(ctx, planning_cycle=ctx.cycle + 1)
        next_prompt_rel = _rel(ctx.root, Path(next_prompt_path)) if next_prompt_path else None
        report_path = self._report_path(ctx)
        report_rel = _rel(ctx.root, report_path)
        state = self.store.research_state
        state["cycle"] = ctx.cycle
        state["updated_at"] = now
        state["last_cycle"] = {
            "cycle": ctx.cycle,
            "task_id": task["id"] if task else None,
            "title": task["title"] if task else "cycle failure",
            "status": "failed",
            "completed_at": now,
            "report": report_rel,
            "claims": {},
            "runtime_seconds": round(runtime_s, 3),
            "error": error_line[:300],
            "next_task_id": next_task["id"] if next_task else None,
        }
        state["next_task_id"] = next_task["id"] if next_task else None
        state["current_focus"] = f"Retry or fix {task['id']}" if task and task.get("status") == "pending" else (f"Implement {next_task['id']}" if next_task else "Review blocked task and report")
        self.store.checkpoint = build_checkpoint(
            self.store, "failed", task["id"] if task else None, next_task, next_prompt_rel, report_rel,
            extra={"error": error_line[:300], "runtime_seconds": round(runtime_s, 3), "budget_remaining_today": budget.remaining_today()},
        )
        report = f"""# Research Cycle {ctx.cycle:04d} - FAILED

- Date (UTC): {now}
- Task: {task['id'] + ' - ' + task['title'] if task else 'none'}
- Status: **failed**
- Runtime: {runtime_s:.3f} s
- Error: `{error_line}`

## What happened

An exception stopped the cycle before claims could be archived. No claim was upgraded.
The failure is recorded in `memory/failed_approaches.json` as `{failed_id}`.
A task is blocked after three failed attempts to avoid endless repetition.

## Traceback

```text
{error_text[-6000:]}
```

## Next

- Next task: {next_task['id'] + ' - ' + next_task['title'] if next_task else 'none'}
- Checkpoint and next prompt were updated; the recovery workflow can restart the loop.
"""
        save_text_atomic(report_path, report)
        self.remember(ctx, notes=[f"cycle {ctx.cycle} failed: {error_line[:160]}"], stats={"failures": 1})
        self.store.save()
        return {"report_path": report_rel, "next_task_id": next_task["id"] if next_task else None, "next_prompt_path": next_prompt_rel}
