"""Interchangeable model backends for PROJECT OMEGA.

- DeterministicBackend: no neural network, always available, rule-based scaffold.
- LlamaCppBackend: talks to a local llama.cpp OpenAI-compatible server only.
- BudgetedBackend: enforces per-cycle call/token limits and falls back to the
  deterministic backend on any error or limit.

No paid API is supported. Non-local URLs are rejected unless the trusted config
explicitly sets allow_non_local to true (default: false).
"""
from __future__ import annotations

import json
import os
import time


def _reject_constant(token: str):
    raise ValueError(f"invalid JSON constant: {token}")
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from urllib.parse import urlparse

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


@dataclass
class LLMResponse:
    text: str
    backend: str
    model: str
    latency_s: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class ModelBackend:
    name = "base"

    def available(self) -> tuple[bool, str]:
        return True, "available"

    def generate(self, prompt: str, system: str = "", max_tokens: int | None = None, temperature: float | None = None) -> LLMResponse:
        raise NotImplementedError


class DeterministicBackend(ModelBackend):
    """Rule-based text scaffold. Never invents mathematical results."""

    name = "deterministic"

    def __init__(self, model: str = "rule-based-scaffold"):
        self.model = model

    def generate(self, prompt: str, system: str = "", max_tokens: int | None = None, temperature: float | None = None) -> LLMResponse:
        t0 = time.perf_counter()
        headings = []
        for line in prompt.splitlines():
            s = line.strip()
            if s.startswith("## ") and s[3:] not in headings:
                headings.append(s[3:])
        bullets = []
        for line in prompt.splitlines():
            s = line.strip()
            if s.startswith("- ") and len(bullets) < 6:
                bullets.append(s[2:])
        text = (
            "Deterministic scaffold (no neural model). This text is a structural echo of the request, "
            "not free-form reasoning and not evidence for any claim.\n"
            f"Sections seen: {', '.join(headings[:10]) or 'none'}.\n"
        )
        if bullets:
            text += "First listed items:\n" + "\n".join(f"- {b}" for b in bullets) + "\n"
        text += "Use the deterministic mathematics and verification engine for every result."
        return LLMResponse(
            text=text,
            backend=self.name,
            model=self.model,
            latency_s=time.perf_counter() - t0,
            prompt_tokens=max(1, len(prompt.split())),
            completion_tokens=len(text.split()),
        )


def is_local_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "http" and (parsed.hostname or "") in LOCAL_HOSTS


class LlamaCppBackend(ModelBackend):
    """OpenAI-compatible client for a local llama.cpp server."""

    name = "llama_cpp"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        model: str = "local-gguf",
        timeout: float = 60.0,
        max_tokens: int = 256,
        temperature: float = 0.2,
        allow_non_local: bool = False,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = float(timeout)
        self.max_tokens = int(max_tokens)
        self.temperature = float(temperature)
        self.allow_non_local = bool(allow_non_local)
        if not self.allow_non_local and not is_local_url(self.base_url):
            raise ValueError(
                f"FreePath policy: refusing non-local model endpoint {self.base_url!r}. "
                "Only a local llama.cpp server on 127.0.0.1/localhost is allowed."
            )

    def _get(self, path: str, timeout: float = 3.0):
        req = urllib.request.Request(self.base_url + path, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")

    def health(self) -> tuple[bool, str]:
        for path in ("/health", "/v1/models"):
            try:
                status, body = self._get(path)
                if status == 200:
                    return True, f"{path} ok"
            except Exception as exc:
                last = str(exc)
        return False, f"unreachable: {last if 'last' in locals() else 'unknown'}"

    def available(self) -> tuple[bool, str]:
        return self.health()

    def generate(self, prompt: str, system: str = "", max_tokens: int | None = None, temperature: float | None = None) -> LLMResponse:
        if not self.allow_non_local and not is_local_url(self.base_url):
            raise ValueError("FreePath policy: non-local model endpoint rejected")
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body = {
            "model": self.model,
            "messages": messages,
            "max_tokens": int(max_tokens if max_tokens is not None else self.max_tokens),
            "temperature": float(temperature if temperature is not None else self.temperature),
            "stream": False,
        }
        req = urllib.request.Request(
            self.base_url + "/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"), parse_constant=_reject_constant)
        if not isinstance(payload, dict):
            raise ValueError("llama.cpp response must be a JSON object")
        latency = time.perf_counter() - t0
        choices = payload.get("choices") or []
        if not choices:
            raise RuntimeError(f"llama.cpp response has no choices: {str(payload)[:200]}")
        text = (choices[0].get("message") or {}).get("content", "")
        usage = payload.get("usage") or {}
        return LLMResponse(
            text=text,
            backend=self.name,
            model=str(payload.get("model", self.model)),
            latency_s=latency,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )


class BudgetedBackend:
    """Per-cycle budget guard with deterministic fallback."""

    def __init__(self, backend: ModelBackend, max_calls: int, max_tokens: int, fallback: ModelBackend | None = None):
        self.backend = backend
        self.fallback = fallback or DeterministicBackend()
        self.max_calls = int(max_calls)
        self.max_tokens = int(max_tokens)
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.fallbacks = 0
        self.errors: list[str] = []

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def stats(self) -> dict:
        return {
            "backend": getattr(self.backend, "name", "unknown"),
            "model": getattr(self.backend, "model", "unknown"),
            "calls": self.calls,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "fallbacks": self.fallbacks,
            "errors": list(self.errors[-3:]),
            "limits": {"max_calls": self.max_calls, "max_tokens": self.max_tokens},
        }

    def generate(self, prompt: str, system: str = "", max_tokens: int | None = None, temperature: float | None = None) -> LLMResponse:
        if self.calls >= self.max_calls or self.total_tokens >= self.max_tokens:
            self.fallbacks += 1
            fb = self.fallback.generate(prompt, system=system, max_tokens=max_tokens, temperature=temperature)
            fb.text = "[budget limit reached; deterministic fallback] " + fb.text
            return fb
        try:
            response = self.backend.generate(prompt, system=system, max_tokens=max_tokens, temperature=temperature)
            self.calls += 1
            self.prompt_tokens += response.prompt_tokens
            self.completion_tokens += response.completion_tokens
            return response
        except Exception as exc:  # noqa: BLE001 - any backend failure falls back
            self.fallbacks += 1
            self.errors.append(f"{type(exc).__name__}: {exc}")
            fb = self.fallback.generate(prompt, system=system, max_tokens=max_tokens, temperature=temperature)
            fb.text = f"[model backend unavailable: {type(exc).__name__}; deterministic fallback] " + fb.text
            fb.error = str(exc)
            return fb


def get_backend(config: dict, mode: str | None = None, max_calls: int | None = None, max_tokens: int | None = None) -> BudgetedBackend:
    llm_cfg = config.get("llm", {})
    budget_cfg = config.get("budget", {})
    mode = mode or os.environ.get("OMEGA_MODEL_MODE") or llm_cfg.get("mode", "auto")
    base_url = os.environ.get("OMEGA_LLM_BASE_URL", llm_cfg.get("base_url", "http://127.0.0.1:8080"))
    model = os.environ.get("OMEGA_LLM_MODEL", llm_cfg.get("model", "local-gguf"))
    deterministic = DeterministicBackend()
    chosen: ModelBackend = deterministic
    if mode != "deterministic":
        try:
            llama = LlamaCppBackend(
                base_url=base_url,
                model=model,
                timeout=llm_cfg.get("timeout_seconds", 60),
                max_tokens=llm_cfg.get("max_tokens", 256),
                temperature=llm_cfg.get("temperature", 0.2),
                allow_non_local=bool(llm_cfg.get("allow_non_local", False)),
            )
            ok, _ = llama.health()
            if ok:
                chosen = llama
            elif mode == "llama_cpp":
                chosen = llama  # calls will fail and fall back deterministically
        except Exception:
            chosen = deterministic
    return BudgetedBackend(
        chosen,
        max_calls=int(max_calls if max_calls is not None else budget_cfg.get("max_llm_calls_per_cycle", 6)),
        max_tokens=int(max_tokens if max_tokens is not None else budget_cfg.get("max_llm_tokens_per_cycle", 3000)),
        fallback=deterministic,
    )
