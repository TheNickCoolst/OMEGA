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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mathematics.status import utc_now  # noqa: E402
from orchestrator.state import json_safe, load_json, save_text_atomic  # noqa: E402

STATUSES = ["UNVERIFIED", "HYPOTHESIS", "CONJECTURE", "NUMERICALLY_SUPPORTED", "FORMALLY_VERIFIED", "EMPIRICALLY_SUPPORTED", "REFUTED"]
VERIFIED_SET = {"FORMALLY_VERIFIED", "NUMERICALLY_SUPPORTED", "EMPIRICALLY_SUPPORTED"}


def _is_safe_child(root: Path, path: Path) -> bool:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    probe = root
    for part in rel.parts:
        probe = probe / part
        try:
            if probe.is_symlink():
                return False
        except OSError:
            return False
    try:
        resolved = path.resolve()
        root_resolved = root.resolve()
    except OSError:
        return False
    return resolved == root_resolved or resolved.is_relative_to(root_resolved)


def _load_doc(path: Path, default: dict, root: Path | None = None) -> dict:
    if root is not None and not _is_safe_child(root, path):
        return dict(default)
    try:
        doc = load_json(path, default)
    except (OSError, ValueError):
        return dict(default)
    return doc if isinstance(doc, dict) else dict(default)


def _dict_items(doc: dict, key: str) -> list[dict]:
    items = doc.get(key, [])
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _safe_int(value, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        body = text[1:] if text[:1] in ("+", "-") else text
        if body.isdigit():
            try:
                return int(text)
            except ValueError:
                return default
    return default


def _status(value, default: str) -> str:
    return value if isinstance(value, str) and value else default


def _read_text(path: Path, root: Path | None = None) -> str:
    if root is not None and not _is_safe_child(root, path):
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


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
    if not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    memory = root / "memory"
    state = _load_doc(memory / "research_state.json", {}, root=root)
    tasks_doc = _load_doc(memory / "task_queue.json", {"tasks": []}, root=root)
    claims_doc = _load_doc(memory / "verified_results.json", {"claims": []}, root=root)
    failed_doc = _load_doc(memory / "failed_approaches.json", {"approaches": []}, root=root)
    usage = _load_doc(memory / "resource_usage.json", {}, root=root)
    checkpoint = _load_doc(memory / "checkpoint.json", {}, root=root)
    hypotheses_doc = _load_doc(root / "hypotheses" / "registry.json", {"hypotheses": []}, root=root)
    models_doc = _load_doc(root / "models" / "registry.json", {"models": []}, root=root)
    config = _load_doc(root / "config" / "omega.json", {}, root=root)
    next_prompt_text = _read_text(memory / "next_prompt.md", root=root) if (memory / "next_prompt.md").exists() else ""

    claims = sorted(
        [c for c in _dict_items(claims_doc, "claims") if isinstance(c.get("id"), str)],
        key=lambda c: (c.get("task_id") if isinstance(c.get("task_id"), str) else "", c.get("id") or ""),
    )
    tasks = _dict_items(tasks_doc, "tasks")
    upcoming = sorted(
        [t for t in tasks if t.get("status") in ("pending", "proposed", "blocked", "in_progress")],
        key=lambda t: (_safe_int(t.get("priority", 999), 999), t.get("id") if isinstance(t.get("id"), str) else ""),
    )
    completed = sorted(
        [t for t in tasks if t.get("status") == "completed"],
        key=lambda t: (_safe_int(t.get("completed_cycle") or 0, 0), t.get("id") if isinstance(t.get("id"), str) else ""),
    )
    hypotheses = sorted(
        [h for h in _dict_items(hypotheses_doc, "hypotheses") if isinstance(h.get("id"), str)],
        key=lambda h: h.get("id", ""),
    )

    reports = []
    reports_dir = root / "reports"
    if reports_dir.exists() and _is_safe_child(root, reports_dir) and reports_dir.is_dir():
        for path in sorted(reports_dir.glob("cycle-*.md")):
            if not _is_safe_child(root, path) or not path.is_file():
                continue
            text = _read_text(path, root=root)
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
    if theories_dir.exists() and _is_safe_child(root, theories_dir) and theories_dir.is_dir():
        for path in sorted(theories_dir.glob("*.md")):
            if not _is_safe_child(root, path) or not path.is_file():
                continue
            text = _read_text(path, root=root)
            theories.append({"file": path.name, "title": _md_title(text, path.stem), "excerpt": _excerpt(text, 260), "content": text[:16000]})

    claims_by_status = {s: 0 for s in STATUSES}
    for c in claims:
        status = _status(c.get("status"), "UNVERIFIED")
        claims_by_status[status] = claims_by_status.get(status, 0) + 1
    verified_count = sum(claims_by_status.get(s, 0) for s in VERIFIED_SET)
    hyp_by_status = {s: 0 for s in STATUSES}
    for h in hypotheses:
        status = _status(h.get("status"), "HYPOTHESIS")
        hyp_by_status[status] = hyp_by_status.get(status, 0) + 1
    failed = _dict_items(failed_doc, "approaches")

    daily = []
    usage_daily = usage.get("daily") if isinstance(usage.get("daily"), dict) else {}
    for date_key in sorted(usage_daily.keys(), reverse=True)[:14]:
        entry = usage_daily[date_key]
        if isinstance(entry, dict):
            daily.append({"date": date_key, **entry})
    raw_history = usage.get("history") if isinstance(usage.get("history"), list) else []
    history = list(reversed([h for h in raw_history if isinstance(h, dict)][-12:]))

    used_models: dict[str, dict] = {}
    for h in raw_history:
        if not isinstance(h, dict):
            continue
        key = f"{h.get('llm_backend', 'deterministic')} / {h.get('llm_model', 'rule-based-scaffold')}"
        item = used_models.setdefault(key, {"backend": h.get("llm_backend"), "model": h.get("llm_model"), "cycles": 0, "llm_calls": 0, "llm_tokens": 0})
        item["cycles"] += 1
        item["llm_calls"] += _safe_int(h.get("llm_calls", 0), 0)
        item["llm_tokens"] += _safe_int(h.get("llm_tokens", 0), 0)

    workflows_dir = root / ".github" / "workflows"
    workflows = []
    if workflows_dir.exists() and _is_safe_child(root, workflows_dir) and workflows_dir.is_dir():
        workflows = sorted(p.name for p in workflows_dir.glob("*.yml") if _is_safe_child(root, p) and p.is_file())

    data = {
        "generated_at": utc_now(),
        "project": "PROJECT OMEGA",
        "source": "https://github.com/TheNickCoolst/OMEGA",
        "state": state,
        "checkpoint": checkpoint,
        "stats": {
            "cycles_completed": _safe_int(state.get("cycle", 0), 0),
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
            "totals": usage.get("totals", {}) if isinstance(usage.get("totals"), dict) else {},
            "limits": usage.get("limits", {}) if isinstance(usage.get("limits"), dict) else (config.get("budget", {}) if isinstance(config.get("budget"), dict) else {}),
            "history": history,
            "updated_at": usage.get("updated_at"),
        },
        "models": {
            "tested_environment": models_doc.get("tested_environment", {}) if isinstance(models_doc.get("tested_environment"), dict) else {},
            "policy": models_doc.get("policy", {}) if isinstance(models_doc.get("policy"), dict) else {},
            "decision": models_doc.get("decision", {}) if isinstance(models_doc.get("decision"), dict) else {},
            "models": _dict_items(models_doc, "models"),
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
    text = json.dumps(json_safe(data), ensure_ascii=False, separators=(",", ":"), default=str, allow_nan=False)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def build_dashboard(root: str | Path) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"root is not a directory: {root}")
    data = build_data(root)
    dashboard_dir = root / "dashboard"
    if dashboard_dir.is_symlink() or not _is_safe_child(root, dashboard_dir):
        raise ValueError("dashboard directory is unsafe or escapes root")
    if dashboard_dir.exists() and not dashboard_dir.is_dir():
        raise ValueError("dashboard directory must be a directory")
    template_path = dashboard_dir / "template.html"
    if not _is_safe_child(root, template_path):
        raise ValueError("dashboard template is unsafe or escapes root")
    if not template_path.exists():
        raise FileNotFoundError(f"dashboard template missing: {template_path}")
    if template_path.is_symlink() or not template_path.is_file():
        raise ValueError("dashboard template must be a regular file")
    try:
        template = template_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read dashboard template: {exc}") from exc
    token = "/*__OMEGA_DATA__*/null"
    if token not in template:
        raise ValueError("dashboard template is missing the data placeholder")
    html = template.replace(token, _safe_json(data), 1)
    safe_data = json_safe(data)
    data_text = json.dumps(safe_data, indent=2, ensure_ascii=False, default=str, allow_nan=False) + "\n"
    outputs = [(dashboard_dir / "data.json", data_text), (dashboard_dir / "index.html", html)]
    for dest, _ in outputs:
        if dest.is_symlink() or not _is_safe_child(root, dest):
            raise ValueError(f"refusing to write dashboard output through symlink or unsafe path: {dest.name}")
        if dest.exists() and not dest.is_file():
            raise ValueError(f"dashboard output is not a regular file: {dest.name}")
    for dest, content in outputs:
        save_text_atomic(dest, content)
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
    try:
        result = build_dashboard(args.root)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
