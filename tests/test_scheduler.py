"""Tests for the 24/7 event-driven scheduler and daily founder report.

Verifies: job registration/interval gating, event-driven subscribers,
gated strategic review (no model call when nothing changed), daily report
built only from genuine records, and the HTTP surface.
"""
import asyncio
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.main import STATE, app, scheduler  # noqa: E402
from app.scheduler.engine import SchedulerEngine  # noqa: E402
from app.scheduler.jobs import CompanyJobs, EventSubscribers, register_all  # noqa: E402

client = TestClient(app)


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# Engine basics
# ---------------------------------------------------------------------------

def test_job_registration_and_interval_gating():
    eng = SchedulerEngine(clock=lambda: eng.now)
    eng.now = 1000.0
    calls = []
    eng.register("tick", 60, lambda: calls.append(1) or {"ok": True})

    # Due on first run (never ran before)
    assert eng.due_jobs() == ["tick"]
    run(eng.run_due())
    assert len(calls) == 1

    # Not due before interval elapses
    eng.now = 1030.0
    assert eng.due_jobs() == []
    run(eng.run_due())
    assert len(calls) == 1

    # Due after interval
    eng.now = 1061.0
    assert eng.due_jobs() == ["tick"]
    run(eng.run_due())
    assert len(calls) == 2


def test_job_error_is_recorded_not_crashing():
    eng = SchedulerEngine()
    eng.register("boom", 1, lambda: 1 / 0)
    result = run(eng.run_job("boom"))
    assert result["status"] == "error"
    assert "division" in result["result"]["error"]
    assert eng.jobs["boom"].run_count == 1


def test_event_emission_and_subscriber_isolation():
    eng = SchedulerEngine()
    seen = []

    def good(e):
        seen.append(e["type"])

    def bad(e):
        raise RuntimeError("subscriber exploded")

    eng.subscribe("payment_received", good)
    eng.subscribe("payment_received", bad)
    evt = eng.emit("payment_received", {"amount_inr": 100})

    # Good subscriber got it; bad subscriber error captured, emit did not raise
    assert seen == ["payment_received"]
    assert evt["handler_errors"] and "exploded" in evt["handler_errors"][0]
    assert eng.status()["event_count"] == 1


# ---------------------------------------------------------------------------
# Company jobs — deterministic, record-based
# ---------------------------------------------------------------------------

def test_daily_report_uses_only_genuine_records():
    jobs = CompanyJobs(
        state=STATE,
        memory=_get_memory(),
        gateway=None,
        snapshot_fn=lambda: {"verified_revenue_inr": STATE["verified_revenue_inr"],
                             "task_count": len(STATE["tasks"]),
                             "deferred_task_count": 0, "emergency_stop": False,
                             "employees_count": 22, "product_count": 0,
                             "lead_count": 0, "pending_approvals": 0},
        strategic_analyzer=None,
    )
    report = jobs.daily_report()
    # Numbers must equal live state — no invented figures
    assert report["verified_revenue_inr"] == STATE["verified_revenue_inr"]
    assert report["tasks_total"] == len(STATE["tasks"])
    assert report["employees"] == 22
    assert "no estimates" in report["data_sources"]
    # Persisted for the founder
    stored = _get_memory().get("reports", f"daily_{report['date']}")
    assert stored is not None and stored["tasks_total"] == report["tasks_total"]


def test_model_health_check_reports_configured_providers():
    from app.main import gateway
    jobs = CompanyJobs(state=STATE, memory=_get_memory(), gateway=gateway,
                       snapshot_fn=lambda: {}, strategic_analyzer=None)
    result = jobs.model_health_check()
    assert set(result["providers"].keys()) == {
        "astra_gateway",
        "supertoken",
        "fallback_gateway",
        "freeai",
    }
    assert result["all_providers_configured"] is False  # no keys in test env
    assert isinstance(result["open_circuits"], list)


def test_strategic_review_skips_model_when_no_change():
    """The core resource-efficiency guarantee: no material change -> no tokens."""
    from app.ceo.brains import StrategicBrain
    from app.main import gateway

    eng = SchedulerEngine()
    jobs = CompanyJobs(
        state=STATE, memory=_get_memory(), gateway=gateway,
        snapshot_fn=lambda: {"verified_revenue_inr": 0.0, "task_count": 0,
                             "deferred_task_count": 0, "emergency_stop": False,
                             "employees_count": 22, "product_count": 0,
                             "lead_count": 0, "pending_approvals": 0},
        strategic_analyzer=StrategicBrain(gateway),
        strategic_planner=StrategicBrain(gateway),
    )
    eng.register("strategic_review", 900, jobs.strategic_review)

    first = run(eng.run_job("strategic_review"))
    assert first["result"]["skipped"] is False  # first run always analyzes

    # Unchanged snapshot -> skipped, no model call on second run
    second = run(eng.run_job("strategic_review"))
    assert second["result"]["skipped"] is True
    assert second["result"]["reason"] == "no_material_change"
    assert second["result"]["model_called"] is False


def test_payment_event_triggers_founder_notification():
    eng = SchedulerEngine()
    jobs_mem = _get_memory()
    subs = EventSubscribers(state=STATE, memory=jobs_mem, emit=eng.emit)
    eng.subscribe("payment_received", subs.on_payment_received)

    eng.emit("payment_received", {"event_id": "evt_x", "amount_inr": 2500.0})

    # Payment persisted to financial memory
    history = jobs_mem.get("finance", "verified_payments") or []
    assert any(p.get("event_id") == "evt_x" for p in history)
    # Reactive escalation produced a founder notification event
    assert any(e["type"] == "founder_notification" for e in eng.events)


def test_task_failed_event_records_failure_history():
    eng = SchedulerEngine()
    subs = EventSubscribers(state=STATE, memory=_get_memory(), emit=eng.emit)
    eng.subscribe("task_failed", subs.on_task_failed)

    eng.emit("task_failed", {"task_id": "t-1", "reason": "provider_down"})
    failures = _get_memory().get("operations", "task_failures") or []
    assert any(f.get("task_id") == "t-1" for f in failures)


# ---------------------------------------------------------------------------
# HTTP surface
# ---------------------------------------------------------------------------

def test_scheduler_status_endpoint():
    resp = client.get("/v1/scheduler")
    assert resp.status_code == 200
    data = resp.json()
    names = {j["name"] for j in data["jobs"]}
    assert {"company_health_check", "model_health_check", "revenue_monitor",
            "strategic_review", "daily_report"} <= names
    assert "recent_events" in data


def test_scheduler_manual_job_run():
    resp = client.post("/v1/scheduler/run/revenue_monitor")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "verified_revenue_inr" in data["result"]

    missing = client.post("/v1/scheduler/run/no_such_job")
    assert missing.status_code == 404


def test_converse_emits_founder_instruction_event():
    before = client.get("/v1/scheduler").json()["event_count"]
    client.post("/v1/ceo/converse", json={"instruction": "Show status report", "session_id": "evt-test"})
    after = client.get("/v1/scheduler").json()["event_count"]
    assert after > before


def test_payment_webhook_emits_payment_received_event():
    import hashlib
    import hmac
    import json as _json

    import uuid as _uuid

    event_id = f"evt_sched_{_uuid.uuid4().hex}"
    payload = _json.dumps({"event_id": event_id, "amount_inr": 750.0}).encode()
    sig = hmac.new(b"test_secret", payload, hashlib.sha256).hexdigest()
    before = client.get("/v1/scheduler").json()["event_count"]
    client.post("/v1/webhooks/razorpay", content=payload,
                headers={"x-razorpay-signature": sig})
    events = client.get("/v1/scheduler").json()["recent_events"]
    assert any(e["type"] == "payment_received" for e in events)
    assert client.get("/v1/scheduler").json()["event_count"] >= before


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _get_memory():
    from app.main import memory
    return memory
