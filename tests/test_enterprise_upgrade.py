"""Enterprise architecture upgrade acceptance tests."""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
sys.path.insert(0, str(ROOT / "services" / "api"))

from aixphonic.domains.finance.ledger import AuthoritativeFinancialLedger  # noqa: E402
from aixphonic.persistence.outbox import DurableStore  # noqa: E402
from aixphonic.tools.mcp.server import MCPToolServer  # noqa: E402
from app.main import app, STATE  # noqa: E402

client = TestClient(app)


def test_decimal_paise_ledger_precision():
    ledger = AuthoritativeFinancialLedger()
    ledger.record_verified_payment("0.10")
    ledger.record_verified_payment("0.20")
    ledger.record_expense("0.05")
    summary = ledger.summary()
    assert summary["verified_received_inr"] == "0.30"
    assert summary["net_profit_inr"] == "0.25"
    assert summary["verified_received_paise"] == 30


def test_durable_store_tasks_outbox_approvals_and_audit(tmp_path):
    store = DurableStore(str(tmp_path / "test.db"))
    store.save_task("t-1", "Build MVP", "queued", "emp-11")
    tasks = store.list_tasks()
    assert len(tasks) == 1 and tasks[0]["id"] == "t-1"

    evt_id = store.enqueue_outbox("task_queued", {"task_id": "t-1"})
    assert evt_id

    app_id = store.create_approval("Deploy v1", "ai_ceo", "critical", {"project": "pro-router"})
    assert len(store.list_approvals("pending")) == 1
    assert store.resolve_approval(app_id, "approved") is True
    assert len(store.list_approvals("approved")) == 1

    store.record_audit("founder", "approve", app_id, "approved", "verified")
    logs = store.list_audit_logs()
    assert logs[0]["actor"] == "founder"


def test_mcp_server_policy_redaction_and_emergency_stop(tmp_path):
    store = DurableStore(str(tmp_path / "mcp.db"))
    stopped = {"active": False}
    mcp = MCPToolServer(emergency_stop_fn=lambda: stopped["active"], audit_fn=store.record_audit)

    # Approval-required tool blocked when approved=False
    blocked = mcp.execute("emp-14", "deploy_production", {"project": "demo"}, approved=False)
    assert blocked["blocked"] is True
    assert blocked["reason"] == "founder_approval_required"

    # Safe tool executes and redacts secrets in audit log
    ok = mcp.execute("emp-01", "company_database_query", {"token": "sk-Ei39FyiQehGUSRNBbVB2Gyqb"}, approved=False)
    assert ok["ok"] is True
    logs = store.list_audit_logs()
    assert "sk-Ei39" not in (logs[0]["detail"] or "")
    assert "[REDACTED]" in (logs[0]["detail"] or "")

    # Emergency stop blocks everything
    stopped["active"] = True
    halted = mcp.execute("emp-01", "company_database_query", {})
    assert halted["blocked"] is True
    assert halted["reason"] == "emergency_stop_active"


def test_enterprise_api_routes():
    assert client.get("/v1/finance/ledger").status_code == 200
    tools = client.get("/v1/mcp/tools").json()
    assert any(t["name"] == "deploy_production" for t in tools)

    ints = client.get("/v1/integrations").json()
    assert len(ints) >= 10
    assert all("missing_env_keys" in i for i in ints)

    created = client.post("/v1/approvals", json={"title": "Publish release", "requested_by": "emp-14", "risk_level": "critical"}).json()
    resolved = client.post(f"/v1/approvals/{created['id']}/resolve", json={"decision": "approved"}).json()
    assert resolved["status"] == "approved"
    assert len(client.get("/v1/audit").json()) >= 1
    assert STATE["emergency_stop"] is False
