"""Free OpenAI-compatible provider: discovery, routing, and chain controls."""
import asyncio
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from app.gateway import ModelGateway  # noqa: E402


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/models":
            self._send(200, {"object": "list", "data": [{"id": "freeai-alpha"}, {"id": "freeai-beta"}]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("content-length", 0))
        self.rfile.read(length)
        self._send(
            200,
            {
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "created": 0,
                "model": "freeai-alpha",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "FREEAI_OK"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
            },
        )


@pytest.fixture(scope="module")
def mock_base_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


def test_discover_models_from_openai_compatible_endpoint(monkeypatch, mock_base_url):
    monkeypatch.setenv("FREEAI_MODELS", "freeai-alpha,freeai-beta")
    gateway = ModelGateway()
    gateway.update_provider("freeai", base_url=mock_base_url, api_key="test-key")

    result = asyncio.run(gateway.discover_models("freeai"))
    assert result["api_key_configured"] is True
    assert result["models"] == ["freeai-alpha", "freeai-beta"]


def test_chat_completion_routes_freeai_model(monkeypatch, mock_base_url):
    monkeypatch.setenv("FREEAI_MODELS", "freeai-alpha,freeai-beta")
    gateway = ModelGateway()
    gateway.update_provider("freeai", base_url=mock_base_url, api_key="test-key")

    out = asyncio.run(
        gateway.chat_completion(
            [{"role": "user", "content": "ping"}],
            ["freeai-alpha"],
        )
    )
    assert out["choices"][0]["message"]["content"] == "FREEAI_OK"
    assert out["_gateway_provider"] == "freeai"
    assert out["_gateway_model"] == "freeai-alpha"


def test_missing_key_is_honest_not_simulated(monkeypatch, mock_base_url):
    monkeypatch.setenv("FREEAI_MODELS", "freeai-alpha")
    gateway = ModelGateway()
    gateway.update_provider("freeai", base_url=mock_base_url, api_key="")

    out = asyncio.run(
        gateway.chat_completion(
            [{"role": "user", "content": "ping"}],
            ["freeai-alpha"],
        )
    )
    assert out["deferred"] is True
    assert any(err.get("error") == "missing_api_key" for err in out["errors"])


def test_chain_endpoint_updates_executive_and_employee_chains(monkeypatch):
    from app import employees as employees_module
    from app.ceo import brains
    from app.main import app

    original_exec = list(brains.EXECUTIVE_CHAIN)
    original_emp = list(employees_module.EXECUTIVE_CHAIN)
    client = TestClient(app)
    try:
        response = client.post(
            "/v1/models/chain",
            json={"models": ["freeai-alpha", "gpt-6.3-astra"], "role": "executive"},
        )
        assert response.status_code == 200
        assert brains.EXECUTIVE_CHAIN == ["freeai-alpha", "gpt-6.3-astra"]
        assert employees_module.EXECUTIVE_CHAIN == ["freeai-alpha", "gpt-6.3-astra"]

        chain = client.get("/v1/models/chain").json()
        assert chain["executive"] == ["freeai-alpha", "gpt-6.3-astra"]

        rejected = client.post(
            "/v1/models/chain",
            json={"models": ["freeai-alpha"], "role": "unknown"},
        )
        assert rejected.status_code == 422
    finally:
        brains.EXECUTIVE_CHAIN[:] = original_exec
        employees_module.EXECUTIVE_CHAIN[:] = original_emp
        client.post(
            "/v1/models/chain",
            json={"models": original_exec, "role": "executive"},
        )