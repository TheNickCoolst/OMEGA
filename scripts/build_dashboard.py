"""Build the self-contained public research dashboard.

Reads memory, reports, hypotheses, theories, failures, resource usage and the
model registry; writes dashboard/index.html and dashboard/data.json. All data
is HTML-escaped in the browser (textContent / escape function) and the embedded
JSON escapes `<`, `>` and `&` so no data can close the script tag.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mathematics.status import utc_now  # noqa: E402
from orchestrator.state import load_json  # noqa: E402

STATUSES = ["UNVERIFIED", "HYPOTHESIS", "CONJECTURE", "NUMERICALLY_SUPPORTED", "FORMALLY_VERIFIED", "EMPIRICALLY_SUPPORTED", "REFUTED"]
VERIFIED_SET = {"FORMALLY_VERIFIED", "NUMERICALLY_SUPPORTED", "EMPIRICALLY_SUPPORTED"}


def _md_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _md_date(text: str) -> str:
    m = re.search(r"Date \(UTC\):\s*([0-9T:\-+Z ]+)", text)
    if m:
        return m.group(1).strip()
    m = re.search(r"Generated:\s*([0-9\-]+)", text)
    return m.group(1) if m else ""


def _excerpt(text: str, limit: int = 420) -> str:
    body = "\n".join(line for line in text.splitlines() if line.strip() and not line.lstrip().startswith(("#", "<!--", "```")))
    body = re.sub(r"[*_`|>]", "", body)
    body = re.sub(r"\s+", " ", body).strip()
    return body[:limit]


def build_data(root: str | Path) -> dict:
    root = Path(root).resolve()
    memory = root / "memory"
    state = load_json(memory / "research_state.json", {})
    tasks_doc = load_json(memory / "task_queue.json", {"tasks": []})
    claims_doc = load_json(memory / "verified_results.json", {"claims": []})
    failed_doc = load_json(memory / "failed_approaches.json", {"approaches": []})
    usage = load_json(memory / "resource_usage.json", {})
    checkpoint = load_json(memory / "checkpoint.json", {})
    hypotheses_doc = load_json(root / "hypotheses" / "registry.json", {"hypotheses": []})
    models_doc = load_json(root / "models" / "registry.json", {"models": []})
    config = load_json(root / "config" / "omega.json", {})
    next_prompt_text = ""
    if (memory / "next_prompt.md").exists():
        next_prompt_text = (memory / "next_prompt.md").read_text(encoding="utf-8")

    claims = sorted(claims_doc.get("claims", []), key=lambda c: (c.get("task_id") or "", c.get("id") or ""))
    tasks = tasks_doc.get("tasks", [])
    upcoming = sorted([t for t in tasks if t.get("status") in ("pending", "proposed", "blocked", "in_progress")], key=lambda t: (int(t.get("priority", 999)), t.get("id", "")))
    completed = sorted([t for t in tasks if t.get("status") == "completed"], key=lambda t: (int(t.get("completed_cycle") or 0), t.get("id", "")))
    hypotheses = sorted(hypotheses_doc.get("hypotheses", []), key=lambda h: h.get("id", ""))

    reports = []
    reports_dir = root / "reports"
    if reports_dir.exists():
        for path in sorted(reports_dir.glob("cycle-*.md")):
            text = path.read_text(encoding="utf-8")
            m = re.search(r"cycle-(\d+)", path.name)
            reports.append({
                "file": path.name,
                "cycle": int(m.group(1)) if m else 0,
                "title": _md_title(text, path.stem),
                "date": _md_date(text),
                "excerpt": _excerpt(text),
                "content": text[:24000],
            })
    reports.sort(key=lambda r: r["cycle"], reverse=True)

    theories = []
    theories_dir = root / "theories"
    if theories_dir.exists():
        for path in sorted(theories_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            theories.append({"file": path.name, "title": _md_title(text, path.stem), "excerpt": _excerpt(text, 260), "content": text[:16000]})

    claims_by_status = {s: 0 for s in STATUSES}
    for c in claims:
        claims_by_status[c.get("status", "UNVERIFIED")] = claims_by_status.get(c.get("status", "UNVERIFIED"), 0) + 1
    verified_count = sum(claims_by_status.get(s, 0) for s in VERIFIED_SET)
    hyp_by_status = {s: 0 for s in STATUSES}
    for h in hypotheses:
        hyp_by_status[h.get("status", "HYPOTHESIS")] = hyp_by_status.get(h.get("status", "HYPOTHESIS"), 0) + 1
    failed = failed_doc.get("approaches", [])

    daily = []
    for date_key in sorted((usage.get("daily") or {}).keys(), reverse=True)[:14]:
        entry = usage["daily"][date_key]
        daily.append({"date": date_key, **entry})
    history = list(reversed((usage.get("history") or [])[-12:]))

    used_models: dict[str, dict] = {}
    for h in usage.get("history", []):
        key = f"{h.get('llm_backend', 'deterministic')} / {h.get('llm_model', 'rule-based-scaffold')}"
        item = used_models.setdefault(key, {"backend": h.get("llm_backend"), "model": h.get("llm_model"), "cycles": 0, "llm_calls": 0, "llm_tokens": 0})
        item["cycles"] += 1
        item["llm_calls"] += int(h.get("llm_calls", 0))
        item["llm_tokens"] += int(h.get("llm_tokens", 0))

    workflows_dir = root / ".github" / "workflows"
    workflows = sorted(p.name for p in workflows_dir.glob("*.yml")) if workflows_dir.exists() else []

    data = {
        "generated_at": utc_now(),
        "project": "PROJECT OMEGA",
        "source": "https://github.com/TheNickCoolst/OMEGA",
        "state": state,
        "checkpoint": checkpoint,
        "stats": {
            "cycles_completed": int(state.get("cycle", 0)),
            "claims_total": len(claims),
            "claims_by_status": claims_by_status,
            "verified_count": verified_count,
            "hypotheses_total": len(hypotheses),
            "hypotheses_by_status": hyp_by_status,
            "active_hypotheses": sum(1 for h in hypotheses if h.get("status") in ("HYPOTHESIS", "CONJECTURE", "UNVERIFIED")),
            "refuted_claims": claims_by_status.get("REFUTED", 0),
            "failed_approaches": len(failed),
            "pending_tasks": sum(1 for t in tasks if t.get("status") == "pending"),
            "proposed_tasks": sum(1 for t in tasks if t.get("status") == "proposed"),
            "completed_tasks": len(completed),
            "blocked_tasks": sum(1 for t in tasks if t.get("status") == "blocked"),
            "last_successful_verification": state.get("last_successful_verification"),
        },
        "claims": claims,
        "hypotheses": hypotheses,
        "tasks": [{k: t.get(k) for k in ("id", "title", "priority", "status", "experiment", "objective", "hypothesis_ids", "claim_ids", "summary", "completed_cycle", "prompt_path", "attempts", "last_error")} for t in tasks],
        "upcoming_tasks": [{k: t.get(k) for k in ("id", "title", "priority", "status", "experiment", "objective", "hypothesis_ids", "prompt_path")} for t in upcoming],
        "completed_tasks": [{k: t.get(k) for k in ("id", "title", "completed_cycle", "summary", "claim_ids")} for t in completed],
        "reports": reports,
        "theories": theories,
        "failed_approaches": failed,
        "resource_usage": {
            "daily": daily,
            "totals": usage.get("totals", {}),
            "limits": usage.get("limits", config.get("budget", {})),
            "history": history,
            "updated_at": usage.get("updated_at"),
        },
        "models": {
            "tested_environment": models_doc.get("tested_environment", {}),
            "policy": models_doc.get("policy", {}),
            "decision": models_doc.get("decision", {}),
            "models": models_doc.get("models", []),
            "used": sorted(used_models.values(), key=lambda x: -x["cycles"]),
        },
        "next_prompt": {
            "path": state.get("next_prompt_path"),
            "content": next_prompt_text[:24000],
        },
        "workflows": workflows,
        "statuses": STATUSES,
    }
    return data


def _safe_json(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def build_dashboard(root: str | Path) -> dict:
    root = Path(root).resolve()
    data = build_data(root)
    dashboard_dir = root / "dashboard"
    template_path = dashboard_dir / "template.html"
    if not template_path.exists():
        raise FileNotFoundError(f"dashboard template missing: {template_path}")
    template = template_path.read_text(encoding="utf-8")
    token = "/*__OMEGA_DATA__*/null"
    if token not in template:
        raise ValueError("dashboard template is missing the data placeholder")
    html = template.replace(token, _safe_json(data), 1)
    (dashboard_dir / "data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (dashboard_dir / "index.html").write_text(html, encoding="utf-8")
    return {
        "index": str(dashboard_dir / "index.html"),
        "data": str(dashboard_dir / "data.json"),
        "bytes": len(html.encode("utf-8")),
        "claims": len(data["claims"]),
        "reports": len(data["reports"]),
        "generated_at": data["generated_at"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    print(json.dumps(build_dashboard(args.root), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
