# FreePath model layer

The research system runs fully without a language model. The deterministic
backend is the default in CI and for all verified results.

## Optional local model

A quantized GGUF model can be served locally with `llama.cpp`:

```bash
# CPU only, free and local
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080 -t 4 -c 2048

# in another shell
OMEGA_LLM_BASE_URL=http://127.0.0.1:8080 OMEGA_LLM_MODEL=local-gguf \
  python scripts/run_cycle.py
```

Rules enforced by `models/runtime.py`:

- Only `http://127.0.0.1`, `http://localhost` and `http://[::1]` are accepted.
- Any other endpoint raises `ValueError` unless the trusted config sets
  `llm.allow_non_local` to `true` (default `false`).
- Calls and tokens are capped per cycle by `config/omega.json`.
- On any error, timeout or limit the call falls back to the deterministic
  scaffold. Errors are recorded in the cycle report.
- Model output is a draft. It is never evidence for a claim.

## Checked models

`registry.json` records licence, source URL, file size, SHA-256 (for tested
files), measured RSS and measured speed. On 2026-12-18 two models were loaded
and benchmarked on 2 CPU threads with `llama.cpp` b13435:

| Model | Licence | File size | RSS | Prompt tok/s | Gen tok/s | Suitability |
| --- | --- | --- | --- | --- | --- | --- |
| SmolLM2-135M-Instruct Q4_K_M | Apache-2.0 | 105 MB | 181 MB | 183 | 83 | fast, too weak for math |
| Qwen2.5-0.5B-Instruct Q4_K_M | Apache-2.0 | 491 MB | 616 MB | 83 | 28 | drafting only; gave a wrong Planck-length formula |

Reproduce the benchmark while a server is running:

```bash
python benchmarks/benchmark_models.py --base-url http://127.0.0.1:8080 \
  --model qwen2.5-0.5b-instruct-q4_k_m --label qwen2.5-0.5b-q4_k_m
```

## Why no larger model is the default

A 0.5B model already used about 600 MB RSS and produced factual errors. Larger
models cost more RAM and time per cycle and still do not provide proofs. The
FreePath budget is 0 EUR and standard runners have limited memory and time, so
deterministic symbolic computation is the reliable path. A future cycle may
benchmark Qwen2.5-1.5B or another permissively licensed model and record the
result in `registry.json`.
