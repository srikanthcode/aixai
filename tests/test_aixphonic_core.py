import hashlib
import hmac
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.main import app, STATE  # noqa: E402

client = TestClient(app)


def test_health_and_22_employees():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["company"] == "Aixphonic"
    assert data["employees_count"] == 22

    emp_resp = client.get("/v1/employees")
    assert emp_resp.status_code == 200
    assert len(emp_resp.json()) == 22


def test_emergency_stop_blocks_execution():
    client.post("/v1/emergency-stop", json={"active": True})
    resp = client.post("/v1/executive/command", json={"instruction": "Launch campaign"})
    assert resp.status_code == 423
    client.post("/v1/emergency-stop", json={"active": False})


def test_razorpay_webhook_signature_and_idempotency():
    STATE["verified_revenue_inr"] = 0.0
    STATE["processed_webhooks"].clear()

    payload = json.dumps({"event_id": "evt_101", "amount_inr": 5000.0}).encode("utf-8")
    sig = hmac.new(b"test_secret", payload, hashlib.sha256).hexdigest()

    # Invalid signature rejected
    bad = client.post("/v1/webhooks/razorpay", content=payload, headers={"x-razorpay-signature": "bad"})
    assert bad.status_code == 401

    # Valid signature accepted
    ok1 = client.post("/v1/webhooks/razorpay", content=payload, headers={"x-razorpay-signature": sig})
    assert ok1.status_code == 200
    assert ok1.json()["verified_revenue_inr"] == 5000.0

    # Duplicate webhook ignored
    ok2 = client.post("/v1/webhooks/razorpay", content=payload, headers={"x-razorpay-signature": sig})
    assert ok2.status_code == 200
    assert ok2.json()["status"] == "duplicate_ignored"
    assert STATE["verified_revenue_inr"] == 5000.0


def test_all_models_unavailable_defers_task():
    async def _defer(*args, **kwargs):
        return {"deferred": True, "reason": "all_models_unavailable", "errors": [{"error": "missing_api_key"}]}

    original = app.routes  # no-op anchor
    from app import main as m
    old = m.gateway.chat_completion
    m.gateway.chat_completion = _defer  # type: ignore[assignment]
    try:
        resp = client.post("/v1/executive/command", json={"instruction": "Plan Q1"})
    finally:
        m.gateway.chat_completion = old  # type: ignore[assignment]
    assert resp.status_code == 200
    data = resp.json()
    assert data["task"]["status"] == "deferred"
    assert data["result"]["deferred"] is True


def test_ceo_converse_stream_returns_sse_events():
    with client.stream("POST", "/v1/ceo/converse/stream", json={"instruction": "company status", "session_id": "founder"}) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        body = "".join(resp.iter_text())
    assert "event: conversation.started" in body
    assert "event: response.delta" in body
    assert "event: response.completed" in body
    assert '"reply":' in body


def test_root_dashboard_and_models_and_memory():
    root = client.get("/")
    assert root.status_code == 200
    assert "Aixphonic AI Company OS" in root.text

    models = client.get("/v1/models")
    assert models.status_code == 200
    mdata = models.json()
    assert len(mdata["primary"]) == 5
    assert len(mdata["fallback"]) == 7

    save = client.post("/v1/memory", json={"category": "founder_preferences", "key": "language", "value": "ta-en"})
    assert save.status_code == 200
    mem_list = client.get("/v1/memory/founder_preferences")
    assert mem_list.status_code == 200
    assert any(item["key"] == "language" and item["value"] == "ta-en" for item in mem_list.json())
