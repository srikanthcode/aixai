"""Tests for the Phase 1 execution spine: founder message -> task -> worker -> result."""
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.main import STATE, app  # noqa: E402

client = TestClient(app)


def test_converse_returns_outcomes():
    STATE["emergency_stop"] = False
    resp = client.post(
        "/v1/ceo/converse",
        json={"instruction": "Research trending AI products we can build quickly", "session_id": "spine"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "outcomes" in data
    assert len(data["outcomes"]) == len(data["tasks_created"])
    for outcome in data["outcomes"]:
        task = outcome.get("task") or {}
        assert "ok" in outcome or "reason" in outcome or "error" in outcome or "status" in task


def test_executive_command_returns_outcomes():
    STATE["emergency_stop"] = False
    resp = client.post(
        "/v1/executive/command",
        json={"instruction": "Research trending AI products we can build quickly"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "outcomes" in data
