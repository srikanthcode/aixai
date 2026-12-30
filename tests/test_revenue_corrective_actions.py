"""Revenue-gap corrective action tests: one internal task per month, no side effects."""
import asyncio
import sys
import tempfile
import os
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from aixphonic.domains.company.autonomous_os import AutonomousCompanyEngine  # noqa: E402
from aixphonic.domains.finance.ledger import AuthoritativeFinancialLedger  # noqa: E402
from aixphonic.domains.finance.targets import DEFAULT_TARGETS  # noqa: E402
from aixphonic.persistence.outbox import DurableStore  # noqa: E402

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
GAP_TASK_ID = "task_revgap_202612_30000"


class DummyStrategic:
    def analyze_snapshot(self, snapshot):
        return {"findings": [], "opportunities": [], "priority": "high"}


class DeferredGateway:
    async def chat_completion(self, **kwargs):
        return {"deferred": True, "errors": [{"error": "missing_api_key"}]}


@pytest.fixture()
def store():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    s = DurableStore(path)
    s.set_setting("revenue_targets", dict(DEFAULT_TARGETS))
    yield s
    os.unlink(path)


def make_engine(store, ledger=None, events=None):
    ledger = ledger or AuthoritativeFinancialLedger()
    employees = [
        SimpleNamespace(id="emp-sales", name="Sales Lead", department="Sales", status="idle"),
        SimpleNamespace(id="emp-01", name="CEO", department="Executive", status="idle"),
    ]
    state = {"emergency_stop": False, "tasks": []}
    events = events if events is not None else []

    def emit(event, payload):
        events.append((event, payload))

    engine = AutonomousCompanyEngine(
        store=store,
        state=state,
        gateway=DeferredGateway(),
        employees=employees,
        strategic_brain=DummyStrategic(),
        finance_ledger=ledger,
        emit_event=emit,
    )
    return engine, ledger, state, events


def _paise(inr: float) -> int:
    return int(round(inr * 100))


def test_creates_one_internal_task_per_month(store):
    engine, _, state, events = make_engine(store)
    task = engine.ensure_revenue_corrective_action(NOW)

    assert task is not None
    assert task["id"] == GAP_TASK_ID
    assert task["status"] == "queued"
    assert task["requires_approval"] is False
    assert task["department"] == "Sales"
    assert "30,000.00" in task["instruction"]
    assert "Do not invent leads, customers, or revenue" in task["instruction"]
    assert "Do not send outreach" in task["instruction"]
    assert any(t["id"] == GAP_TASK_ID for t in store.list_tasks(limit=50))
    assert store.get_setting("rev_gap_action_202612") == {"task_id": GAP_TASK_ID, "count": 1}
    assert len(events) == 1 and events[0][0] == "revenue_gap.task_created"
    assert len(state["tasks"]) == 1


def test_second_call_is_idempotent(store):
    engine, _, _, _ = make_engine(store)
    first = engine.ensure_revenue_corrective_action(NOW)
    second = engine.ensure_revenue_corrective_action(NOW)
    assert first is not None
    assert second is not None
    assert second["id"] == GAP_TASK_ID
    assert len([t for t in store.list_tasks(limit=50) if t["id"] == GAP_TASK_ID]) == 1


def test_completed_task_creates_one_followup_then_stops(store):
    engine, _, _, _ = make_engine(store)
    base = engine.ensure_revenue_corrective_action(NOW)
    assert base is not None and base["id"] == GAP_TASK_ID
    store.save_task(GAP_TASK_ID, "done", "completed", "emp-sales", result_summary="done")

    follow = engine.ensure_revenue_corrective_action(NOW)
    assert follow is not None
    assert follow["id"] == GAP_TASK_ID + "_r1"

    store.save_task(follow["id"], "done", "completed", "emp-sales", result_summary="done")
    assert engine.ensure_revenue_corrective_action(NOW) is None
    gap_tasks = [t for t in store.list_tasks(limit=50) if t["id"].startswith("task_revgap_")]
    assert len(gap_tasks) == 2


def test_no_task_when_month_is_on_target(store):
    store.record_payment(
        "p1", _paise(30000), {"amount_inr": 300}, "2026-12-15T10:00:00+00:00"
    )
    engine, _, _, events = make_engine(store)
    assert engine.ensure_revenue_corrective_action(NOW) is None
    assert events == []


def test_emergency_stop_blocks_task(store):
    engine, _, state, _ = make_engine(store)
    state["emergency_stop"] = True
    assert engine.ensure_revenue_corrective_action(NOW) is None
    assert store.list_tasks(limit=50) == []


def test_created_task_executes_and_defers_honestly(store):
    engine, _, _, _ = make_engine(store)
    task = engine.ensure_revenue_corrective_action(NOW)
    assert task is not None
    result = asyncio.run(engine.execute_task(task["id"]))
    assert result["ok"] is True
    assert result["task"]["status"] == "deferred"
    assert "all models unavailable" in result["task"]["result_summary"].lower()