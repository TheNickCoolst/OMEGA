"""Tests for the FreePath model runtime (deterministic + local llama.cpp only)."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from models.runtime import BudgetedBackend, DeterministicBackend, LlamaCppBackend, get_backend, is_local_url


class _Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        elif self.path == "/v1/models":
            self._send(200, {"data": [{"id": "mock-local"}]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        request = json.loads(raw.decode("utf-8"))
        if self.path == "/v1/chat/completions":
            self._send(200, {
                "model": "mock-local",
                "choices": [{"message": {"role": "assistant", "content": "mock reply: " + request["messages"][-1]["content"][:20]}}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3},
            })
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):  # noqa: D401
        return


@pytest.fixture
def mock_llama():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


class _ExplodingBackend:
    name = "exploding"
    model = "boom"

    def available(self):
        return True, "yes"

    def generate(self, prompt, system="", max_tokens=None, temperature=None):
        raise RuntimeError("simulated backend failure")


def test_is_local_url_rules():
    assert is_local_url("http://127.0.0.1:8080")
    assert is_local_url("http://localhost:8080/v1")
    assert is_local_url("http://[::1]:8080")
    assert not is_local_url("https://127.0.0.1:8080")
    assert not is_local_url("http://api.openai.com")
    assert not is_local_url("http://10.0.0.5:8080")
    assert not is_local_url("http://localhost.evil.com:8080")
    assert not is_local_url("http://127.0.0.1:8080@evil.com")


def test_llama_cpp_rejects_non_local_urls():
    for url in ("https://api.openai.com/v1", "http://192.168.1.10:8080", "http://localhost.evil.com:8080", "https://127.0.0.1:8080"):
        with pytest.raises(ValueError):
            LlamaCppBackend(base_url=url)


def test_llama_cpp_backend_against_local_mock(mock_llama):
    backend = LlamaCppBackend(base_url=mock_llama, model="mock-local", timeout=5)
    ok, detail = backend.health()
    assert ok is True, detail
    response = backend.generate("hello local model", system="be brief", max_tokens=16)
    assert response.text.startswith("mock reply:")
    assert response.backend == "llama_cpp"
    assert response.model == "mock-local"
    assert response.prompt_tokens == 5 and response.completion_tokens == 3
    assert response.latency_s >= 0


def test_llama_cpp_rejects_non_finite_json_payload(mock_llama, monkeypatch):
    import models.runtime as rt

    original_handler = None
    # Patch the mock server's do_POST by monkeypatching urlopen? Instead, use a custom server.
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class _NanHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def do_POST(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"model":"m","choices":[{"message":{"content":"x"}}],"usage":{},"n":NaN}')

        def log_message(self, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), _NanHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}"
        backend = LlamaCppBackend(base_url=url, model="m", timeout=5)
        with pytest.raises(ValueError, match="invalid JSON constant"):
            backend.generate("hi")
    finally:
        server.shutdown()
        server.server_close()


def test_budgeted_backend_enforces_call_limit():
    inner = LlamaCppBackend(base_url="http://127.0.0.1:1", model="unused")
    backend = BudgetedBackend(inner, max_calls=1, max_tokens=1000)
    # bypass network by using a mock backend through the same guard
    backend.backend = DeterministicBackend()
    first = backend.generate("first")
    second = backend.generate("second")
    assert "[budget limit reached" not in first.text
    assert second.text.startswith("[budget limit reached; deterministic fallback]")
    stats = backend.stats()
    assert stats["calls"] == 1
    assert stats["fallbacks"] == 1
    assert stats["backend"] == "deterministic"


def test_budgeted_backend_falls_back_on_error():
    backend = BudgetedBackend(_ExplodingBackend(), max_calls=5, max_tokens=1000)
    response = backend.generate("please compute")
    assert "deterministic fallback" in response.text
    stats = backend.stats()
    assert stats["fallbacks"] == 1
    assert stats["calls"] == 0
    assert any("simulated backend failure" in e for e in stats["errors"])


def test_budgeted_backend_token_limit():
    backend = BudgetedBackend(DeterministicBackend(), max_calls=10, max_tokens=1)
    first = backend.generate("first")
    assert not first.text.startswith("[budget limit reached")
    second = backend.generate("second")
    assert second.text.startswith("[budget limit reached; deterministic fallback]")
    assert backend.stats()["fallbacks"] == 1


def test_get_backend_deterministic_and_non_local_fallback(monkeypatch):
    monkeypatch.delenv("OMEGA_MODEL_MODE", raising=False)
    monkeypatch.delenv("OMEGA_LLM_BASE_URL", raising=False)
    cfg = {
        "budget": {"max_llm_calls_per_cycle": 3, "max_llm_tokens_per_cycle": 500},
        "llm": {"base_url": "https://api.openai.com/v1", "model": "x", "allow_non_local": False},
    }
    backend = get_backend(cfg, mode="deterministic")
    assert backend.stats()["backend"] == "deterministic"
    out = backend.generate("hello")
    assert out.backend == "deterministic"
    fallback = get_backend(cfg, mode="auto")
    assert fallback.stats()["backend"] == "deterministic"
    assert fallback.generate("hello").backend == "deterministic"


def test_get_backend_uses_local_mock_when_available(monkeypatch, mock_llama):
    monkeypatch.setenv("OMEGA_LLM_BASE_URL", mock_llama)
    monkeypatch.delenv("OMEGA_MODEL_MODE", raising=False)
    cfg = {
        "budget": {"max_llm_calls_per_cycle": 3, "max_llm_tokens_per_cycle": 500},
        "llm": {"base_url": "http://127.0.0.1:8080", "model": "mock-local", "timeout_seconds": 5, "max_tokens": 32, "temperature": 0.1, "allow_non_local": False},
    }
    backend = get_backend(cfg, mode="auto")
    assert backend.stats()["backend"] == "llama_cpp"
    response = backend.generate("local test")
    assert response.text.startswith("mock reply:")
    stats = backend.stats()
    assert stats["calls"] == 1 and stats["total_tokens"] == 8


def test_run_cycle_llm_backend_rejects_malformed_or_non_utf8_config(tmp_path):
    from scripts.run_cycle import _llm_backend

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "omega.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        _llm_backend(tmp_path, "deterministic")
    (config_dir / "omega.json").write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError, match="cannot read config/omega.json"):
        _llm_backend(tmp_path, "deterministic")


def test_run_cycle_cli_reports_non_utf8_memory_state(fresh_repo):
    (fresh_repo / "memory" / "research_state.json").write_bytes(b"\xff\xfe")
    root = Path(__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, str(root / "scripts" / "run_cycle.py"), "--root", str(fresh_repo), "--task-id", "T-001"],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["status"] == "error"
    assert "cannot read memory/research_state.json" in payload["error"]
