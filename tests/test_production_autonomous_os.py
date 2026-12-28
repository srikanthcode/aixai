"""Production tests for the 24/7 Autonomous Aixphonic AI Company OS."""
import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "services" / "worker"))
sys.path.insert(0, str(ROOT / "backend" / "src"))

from app.gateway import ModelGateway  # noqa: E402
from app.main import STATE, app, finance_ledger  # noqa: E402
from instabox_worker import InstaBoxWorker  # noqa: E402

client = TestClient(app)


def test_voice_emergency_stop_activates_and_persists():
    client.post("/v1/emergency-stop", json={"active": False})
    r = client.post("/v1/ceo/converse", json={"instruction": "Stop everything right now", "session_id": "es-test"})
    assert r.status_code == 200
    assert r.json()["intent"] == "emergency_stop"
    assert STATE["emergency_stop"] is True
    assert client.get("/health").json()["emergency_stop"] is True
    # Reset cleanly
    client.post("/v1/emergency-stop", json={"active": False})
    assert STATE["emergency_stop"] is False


def test_gateway_auth_failure_opens_provider_circuit_without_cascading():
    gw = ModelGateway(max_retries_per_endpoint=0)
    gw.providers["supertoken"]["api_key"] = "bad_key"
    mock_resp = MagicMock()
    mock_resp.status_code = 401

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.gateway.httpx.AsyncClient", return_value=mock_client):
        res = asyncio.run(
            gw.chat_completion(
                messages=[{"role": "user", "content": "hi"}],
                fallback_chain=[
                    "st/deepseek-v4.1-flash-free",
                    "st/MiniMaxAI/MiniMax-M2.7:FREE",
                    "st/zai-org/GLM-5.3-Flash:FREE",
                ],
            )
        )
    assert res["deferred"] is True
    # Only ONE HTTP call made because 401 opened the supertoken provider circuit immediately!
    assert mock_client.post.call_count == 1
    assert gw.circuit_breaker.is_open("supertoken") is True
    assert res["errors"][1]["error"] == "provider_skipped_after_auth_failure"


def test_product_factory_quality_gate_and_advance():
    p = client.post(
        "/v1/products/discover",
        json={
            "name": "DocPulse AI",
            "target_customer": "Clinics",
            "problem": "Manual appointment reminders",
            "demand_score": 9.0,
            "willingness_to_pay": 8.5,
            "feasibility": 8.5,
        },
    ).json()
    assert p["stage"] == "Validated"
    pid = p["id"]

    # Advance Validated -> Plan -> Design -> Develop -> Test
    for expected in ["Plan", "Design", "Develop", "Test"]:
        r = client.post(f"/v1/products/{pid}/advance")
        assert r.status_code == 200
        assert r.json()["stage"] == expected

    # Blocked at Review without verified build & passing tests!
    blocked = client.post(f"/v1/products/{pid}/advance")
    assert blocked.status_code == 409

    # Verify build & tests, then advance to Review & Deploy
    client.post(f"/v1/products/{pid}/verify-build", json={"build_verified": True, "tests_passed": True})
    assert client.post(f"/v1/products/{pid}/advance").json()["stage"] == "Review"
    assert client.post(f"/v1/products/{pid}/advance").json()["stage"] == "Deploy"


def test_crm_consent_optout_and_honest_email_outbox():
    l_ok = client.post(
        "/v1/crm/leads",
        json={"name": "Arun", "company": "Zeta", "email": "arun@zeta.test", "requirement": "Web app", "consent_email": True},
    ).json()
    l_no = client.post(
        "/v1/crm/leads",
        json={"name": "Bala", "company": "Beta", "email": "bala@beta.test", "requirement": "SEO", "consent_email": False},
    ).json()
    l_opt = client.post(
        "/v1/crm/leads",
        json={"name": "Chitra", "company": "Gamma", "email": "chitra@gamma.test", "requirement": "CRM", "consent_email": True},
    ).json()
    client.post(f"/v1/crm/leads/{l_opt['id']}/opt-out")

    cmp_email = client.post(
        "/v1/marketing/campaigns",
        json={"title": "Launch Mail", "channel": "email", "subject": "Hello", "body": "Hi {{name}} from {{company}}"},
    ).json()
    dispatched = client.post(f"/v1/marketing/campaigns/{cmp_email['id']}/dispatch").json()
    # Without SMTP creds, never fabricates "sent" — honestly queues eligible consented leads only!
    assert dispatched["sent_count"] == 0
    assert dispatched["queued_count"] >= 1
    assert dispatched["suppressed_count"] >= 2
    assert dispatched["status"] == "queued_missing_email_credentials"

    # Community campaign stays compliant draft in outbox
    cmp_comm = client.post(
        "/v1/marketing/campaigns",
        json={"title": "Dev Launch", "channel": "community_post", "subject": "", "body": "Show HN draft"},
    ).json()
    d_comm = client.post(f"/v1/marketing/campaigns/{cmp_comm['id']}/dispatch").json()
    assert d_comm["status"] == "queued_policy_review"
    assert l_ok["id"] and l_no["id"]


def test_expense_and_memory_delete_and_autonomous_cycle():
    before_exp = finance_ledger.operating_expenses_paise
    r_exp = client.post("/v1/finance/expense", json={"category": "hosting", "description": "Render plan", "amount_inr": "125.50"})
    assert r_exp.status_code == 200
    assert finance_ledger.operating_expenses_paise == before_exp + 12550

    client.post("/v1/memory", json={"category": "founder_preferences", "key": "temp_pref", "value": "x"})
    assert client.delete("/v1/memory/founder_preferences/temp_pref").status_code == 200
    assert client.delete("/v1/memory/founder_preferences/temp_pref").status_code == 404

    client.post("/v1/emergency-stop", json={"active": False})
    cyc = client.post("/v1/company/run-cycle")
    assert cyc.status_code == 200
    assert cyc.json()["status"] == "completed"
    assert len(client.get("/v1/company/cycles").json()) >= 1


def test_instabox_worker_missing_env_and_razorpay_prod_fail_closed(monkeypatch):
    monkeypatch.delenv("INSTABOX_SSH_USER", raising=False)
    w = InstaBoxWorker()
    res = asyncio.run(w.run_opencode("echo hello"))
    assert res["ok"] is False and res["blocked"] is True
    assert res["reason"] == "missing_env:INSTABOX_SSH_USER"

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("RAZORPAY_WEBHOOK_SECRET", raising=False)
    bad = client.post("/v1/webhooks/razorpay", content=b"{}", headers={"x-razorpay-signature": "x"})
    assert bad.status_code == 503
