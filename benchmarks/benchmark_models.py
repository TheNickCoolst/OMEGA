"""Benchmark a local llama.cpp server (or the deterministic backend).

Writes JSON results with measured latency, tokens/s, token counts and excerpted
outputs. Never sends data to a non-local host.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.runtime import DeterministicBackend, LlamaCppBackend, is_local_url  # noqa: E402

PROMPTS = [
    "Define the Planck length in one sentence and give its formula in terms of G, hbar and c.",
    "A dimensionless constant is a pure number. Explain in two sentences why G, hbar and c alone cannot fix the fine-structure constant.",
    "Write one short, cautious research note title for testing whether a discrete graph has a stable spectral dimension.",
]


def benchmark_backend(backend, prompts: list[str], max_tokens: int = 48, temperature: float = 0.2) -> dict:
    runs = []
    for prompt in prompts:
        t0 = time.perf_counter()
        try:
            resp = backend.generate(prompt, system="Answer briefly. Do not invent results.", max_tokens=max_tokens, temperature=temperature)
            wall = time.perf_counter() - t0
            gen_tps = resp.completion_tokens / resp.latency_s if resp.latency_s > 0 and resp.completion_tokens else None
            prompt_tps = resp.prompt_tokens / resp.latency_s if resp.latency_s > 0 and resp.prompt_tokens else None
            runs.append({
                "prompt": prompt,
                "wall_s": round(wall, 4),
                "latency_s": round(resp.latency_s, 4),
                "prompt_tokens": resp.prompt_tokens,
                "completion_tokens": resp.completion_tokens,
                "prompt_tokens_per_s": round(prompt_tps, 2) if prompt_tps else None,
                "generation_tokens_per_s": round(gen_tps, 2) if gen_tps else None,
                "text_excerpt": resp.text[:400],
                "error": resp.error,
            })
        except Exception as exc:  # noqa: BLE001
            runs.append({"prompt": prompt, "error": f"{type(exc).__name__}: {exc}", "text_excerpt": ""})
    gen_rates = [r["generation_tokens_per_s"] for r in runs if r.get("generation_tokens_per_s")]
    prompt_rates = [r["prompt_tokens_per_s"] for r in runs if r.get("prompt_tokens_per_s")]
    latencies = [r["latency_s"] for r in runs if r.get("latency_s") is not None]
    return {
        "backend": backend.name,
        "model": backend.model,
        "max_tokens": max_tokens,
        "runs": runs,
        "summary": {
            "n_runs": len(runs),
            "errors": sum(1 for r in runs if r.get("error")),
            "mean_generation_tokens_per_s": round(sum(gen_rates) / len(gen_rates), 2) if gen_rates else None,
            "mean_prompt_tokens_per_s": round(sum(prompt_rates) / len(prompt_rates), 2) if prompt_rates else None,
            "mean_latency_s": round(sum(latencies) / len(latencies), 4) if latencies else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--model", default="local-gguf")
    parser.add_argument("--label", default="local-model")
    parser.add_argument("--max-tokens", type=int, default=48)
    parser.add_argument("--deterministic", action="store_true")
    parser.add_argument("--out", default=None)
    parser.add_argument("--server-rss-kb", type=int, default=None, help="measured RSS of the local llama-server process in KB")
    args = parser.parse_args()

    if args.deterministic:
        backend = DeterministicBackend()
        env = {"note": "deterministic rule-based scaffold; no model file"}
    else:
        if not is_local_url(args.base_url):
            raise SystemExit("FreePath policy: only a local llama.cpp endpoint is allowed")
        backend = LlamaCppBackend(base_url=args.base_url, model=args.model, timeout=120, max_tokens=args.max_tokens)
        ok, reason = backend.health()
        if not ok:
            raise SystemExit(f"llama.cpp server not reachable: {reason}")
        env = {
            "cpu_count": os.cpu_count(),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "base_url": args.base_url,
        }
        if args.server_rss_kb is not None:
            env["server_rss_kb"] = int(args.server_rss_kb)
    result = benchmark_backend(backend, PROMPTS, max_tokens=args.max_tokens)
    result["environment"] = env
    result["timestamp"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    out = Path(args.out) if args.out else ROOT / "benchmarks" / "results" / f"{args.label}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(out), "summary": result["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
