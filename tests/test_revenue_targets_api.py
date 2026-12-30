import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from app import main as api_main  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def test_targets_api_roundtrip_and_validation():
    before = client.get("/v1/finance/targets")
    assert before.status_code == 200
    original = before.json()["targets"]

    try:
        updated = client.post("/v1/finance/targets", json={"monthly_revenue_target_inr": 12345})
        assert updated.status_code == 200
        body = updated.json()
        assert body["targets"]["monthly_revenue_target_inr"] == 12345
        assert body["periods"]["this_month"]["revenue"]["target_inr"] == 12345

        rejected = client.post("/v1/finance/targets", json={"not_a_target": 1})
        assert rejected.status_code == 422

        restored = client.post("/v1/finance/targets", json=original)
        assert restored.status_code == 200
        assert restored.json()["targets"] == original
    finally:
        client.post("/v1/finance/targets", json=original)


def test_act_endpoint_creates_or_reports_no_action(monkeypatch):
    sentinel = {"id": "task_test_gap", "status": "queued", "requires_approval": False}

    def fake(now=None):
        return sentinel

    monkeypatch.setattr(api_main.autonomous_os, "ensure_revenue_corrective_action", fake)
    created = client.post("/v1/finance/targets/act")
    assert created.status_code == 200
    body = created.json()
    assert body["created"] is True
    assert body["task"]["id"] == "task_test_gap"

    monkeypatch.setattr(api_main.autonomous_os, "ensure_revenue_corrective_action", lambda now=None: None)
    none = client.post("/v1/finance/targets/act")
    assert none.status_code == 200
    assert none.json() == {"created": False, "reason": "no_verified_gap_or_already_handled_this_month"}