"""Generation of complete follow-up task prompts.

Every generated prompt contains all mandatory fields from the master directive:
task ID, scientific goal, current state, equations, known results, failed
approaches, next steps, affected files, expected results, verification methods,
abort criteria, resource limits, commit requirements, and role assignments.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

ROLES = [
    ("Director", "Confirm priority, keep this prompt authoritative, update memory at the end."),
    ("Mathematics Agent", "Check the stated equations, exact algebra and proof obligations; add symbolic or formal checks where needed."),
    ("Theoretical Physics Agent", "Audit physical assumptions, units, limits and the scope of every interpretation."),
    ("Discovery Agent", "Propose at most one falsifiable hypothesis variant; mark it HYPOTHESIS until checked. Do not assert results."),
    ("Simulation Agent", "Implement bounded deterministic numerics with fixed seeds; record runtime and memory."),
    ("Verification Agent", "Run all mandatory checks through VerificationEngine; attach a reproducibility hash."),
    ("Critic Agent", "Try to refute the claim: edge cases, hidden assumptions, counterexamples, numerical instability, scope overreach."),
    ("Optimization Agent", "Profile runtime and memory; keep experiments inside the resource limits; suggest bounded improvements."),
    ("Infrastructure Agent", "Check memory schema, budget, workflow validation and that the publication split is intact."),
    ("Archivist", "Write the report, update verified_results, hypotheses, failures, checkpoint and the next prompt."),
]


def slugify(text: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "task"


def _bullets(items, fallback: str) -> str:
    if isinstance(items, str):
        items = [items]
    items = [str(x).strip() for x in (items or []) if str(x).strip()]
    if not items:
        items = [fallback]
    return "\n".join(f"- {item}" for item in items)


def _known_results(store, task: dict) -> str:
    claims = store.verified_results.get("claims", [])
    if not claims:
        return "- No verified claims yet. Start from the task statement and stated assumptions."
    lines = []
    ids = set(task.get("hypothesis_ids", []))
    relevant = [c for c in claims if c.get("hypothesis_id") in ids] or claims
    for c in relevant[-10:]:
        lines.append(f"- {c['id']} [{c['status']}]: {c['title']} (task {c.get('task_id', 'n/a')}, cycle {c.get('cycle', 'n/a')})")
    return "\n".join(lines)


def _failed(store, task: dict) -> str:
    approaches = store.failed_approaches.get("approaches", [])
    if not approaches:
        return "- None recorded yet. Check memory/failed_approaches.json before repeating an approach."
    lines = []
    for a in approaches[-8:]:
        lines.append(f"- {a.get('id', 'F-?')} [{a.get('status', 'FAILED')}] {a.get('title', '')}: {a.get('reason', '')}")
    return "\n".join(lines)


def _state(store, cycle: int) -> str:
    state = store.research_state
    return (
        f"- Completed cycles before this task: {state.get('cycle', 0)}; planning for cycle {cycle}.\n"
        f"- Current focus: {state.get('current_focus', 'initial research program')}.\n"
        f"- Last cycle: {state.get('last_cycle', {}).get('status', 'n/a')} (task {state.get('last_cycle', {}).get('task_id', 'n/a')}).\n"
        f"- Verified claims in memory: {len(store.verified_results.get('claims', []))}; failed approaches: {len(store.failed_approaches.get('approaches', []))}.\n"
        f"- Autonomous loop: read memory/checkpoint.json and memory/next_prompt.md; run tests before and after."
    )


def build_prompt(task: dict, store, cycle: int, kind: str = "executable") -> str:
    task_id = task.get("id", "T-???")
    title = task.get("title", "Untitled task")
    resources = task.get("resource_limits", {})
    res_text = ", ".join(f"{k}={v}" for k, v in resources.items()) or "max_runtime_seconds=300, max_llm_calls=2"
    if kind == "implementation":
        goal_prefix = (
            "This task is PROPOSED and has no executable experiment yet. Implement it completely, "
            "then execute it through the research cycle. "
        )
        default_next = [
            "Read the existing experiments and verification engine; reuse their patterns.",
            "Implement the physics/simulation module and the experiment runner; register it in experiments/registry.py.",
            "Add focused tests and run python -m pytest and python scripts/verify_all.py.",
            "Run python scripts/run_cycle.py --task-id " + task_id + " and inspect the assigned statuses.",
            "Update memory, report, theory note and next prompt through the cycle; do not hand-edit verified results.",
        ]
    else:
        goal_prefix = "This task is executable with the current repository. "
        default_next = [
            "Run python -m pytest and python scripts/verify_all.py before starting.",
            "Run python scripts/run_cycle.py --task-id " + task_id + ".",
            "Inspect reports/cycle-*.md, memory/verified_results.json and the Critic findings.",
            "Fix any failed essential check; never weaken a check to pass.",
        ]
    expected = task.get("expected_results") or [
        "A clear classification using only the seven allowed statuses.",
        "No physical or empirical claim beyond the stated model and assumptions.",
    ]
    today = datetime.now(timezone.utc).date().isoformat()
    lines = [
        f"# OMEGA FOLLOW-UP TASK PROMPT - {task_id}: {title}",
        "",
        f"Generated: {today} (UTC) | Target cycle: {cycle} | Prompt kind: {kind} | Repository: PROJECT OMEGA",
        "Binding rules: MASTER_PROMPT.md, CLAUDE.md, RESEARCH_CONSTITUTION.md, SCIENTIFIC_STANDARDS.md, FREEPATH_POLICY.md.",
        "",
        "## Task ID",
        f"{task_id} ({'implementation' if kind == 'implementation' else 'execution'}; priority {task.get('priority', 'unset')}; status {task.get('status', 'unset')})",
        "",
        "## Scientific Goal",
        goal_prefix + (task.get("objective") or "State a precise, checkable objective for this task."),
        "",
        "## Current Research State",
        _state(store, cycle),
        "",
        "## Relevant Equations",
        _bullets(task.get("equations"), "No equations recorded yet; derive and state them exactly before coding."),
        "",
        "## Known Results",
        _known_results(store, task),
        "",
        "## Failed Approaches",
        _failed(store, task),
        "",
        "## Concrete Next Steps",
        _bullets(task.get("next_steps") or default_next, "Implement, verify, criticise, archive."),
        "",
        "## Affected Files",
        _bullets(task.get("affected_files"), "experiments/, physics/, tests/, memory/ (via cycle only)."),
        "",
        "## Expected Scientific Results",
        _bullets(expected, "Classify every claim explicitly; keep hypotheses as HYPOTHESIS."),
        "",
        "## Mandatory Verification Methods",
        _bullets(task.get("verification_methods"), "At least two independent checks; Critic audit; reproducibility hash."),
        "",
        "## Abort Criteria",
        _bullets(task.get("abort_criteria"), "Stop if an essential check fails, the runtime exceeds the limit, or a needed assumption is undocumented."),
        "",
        "## Resource Limits",
        f"- {res_text}; daily cap from config/omega.json (max_cycles_per_day=12).",
        "- Zero cost only: no paid API, runner, server, storage or subscription. Local deterministic engine first.",
        "",
        "## Commit Requirements",
        _bullets(task.get("commit_requirements"), "All tests pass; no fake results; meaningful commit message; never commit secrets."),
        "",
        "## Agent Role Assignments",
        "\n".join(f"- **{role}**: {duty}" for role, duty in ROLES),
        "",
        "## Handoff",
        "1. Read memory/research_state.json, memory/checkpoint.json, memory/task_queue.json, memory/verified_results.json, memory/failed_approaches.json.",
        "2. Check the daily budget in memory/resource_usage.json.",
        "3. Implement or execute only this task, then run the cycle; the Archivist updates memory and generates the next prompt.",
        "4. Push verified work; autonomous cycles use research branch -> PR -> verification -> auto-merge.",
        "5. A passed test is not a physical theory. State assumptions and scope in every claim.",
        "",
    ]
    return "\n".join(lines)


def prompt_path(root: Path, task: dict) -> Path:
    return Path(root) / "prompts" / "generated" / f"{task.get('id', 'T-???')}-{slugify(task.get('title', 'task'))}.md"


def write_prompt(root: Path, task: dict, store, cycle: int, kind: str = "executable") -> Path:
    path = prompt_path(root, task)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_prompt(task, store, cycle, kind=kind), encoding="utf-8")
    return path
