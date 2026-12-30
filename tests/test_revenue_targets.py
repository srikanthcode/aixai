"""Revenue target and verified period variance tests."""
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from aixphonic.domains.finance.ledger import AuthoritativeFinancialLedger  # noqa: E402
from aixphonic.domains.finance.targets import (  # noqa: E402
    DEFAULT_TARGETS,
    build_summary,
    normalize_targets,
)
from aixphonic.persistence.outbox import DurableStore  # noqa: E402

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def store():
    fd, path = tempfile.mkstemp(suffix=".db")
    import os

    os.close(fd)
    s = DurableStore(path)
    yield s
    os.unlink(path)


def _paise(inr: float) -> int:
    return int(round(inr * 100))


def test_defaults_match_founder_targets(store):
    targets = normalize_targets(store.get_setting("revenue_targets"))
    assert targets == DEFAULT_TARGETS
    assert targets["required_paying_customers"] == 61
    assert targets["estimated_qualified_visitors"] == 1220
    assert targets["required_paying_customers"] * targets["average_monthly_revenue_per_customer_inr"] >= targets[
        "monthly_revenue_target_inr"
    ]
    assert -(-targets["required_paying_customers"] * 100 // 5) == targets["estimated_qualified_visitors"]


def test_zero_revenue_is_not_fabricated(store):
    summary = build_summary(store, AuthoritativeFinancialLedger(), NOW).to_dict()
    today = summary["periods"]["today"]["revenue"]
    month = summary["periods"]["this_month"]["revenue"]
    assert today["actual_inr"] == 0
    assert today["gap_inr"] == -1000
    assert month["actual_inr"] == 0
    assert month["gap_inr"] == -30000
    customers = summary["periods"]["this_month"]["customers"]
    assert customers["customer_gap_estimate"] == 61
    assert customers["qualified_visitors_needed_estimate"] == 1220
    assert summary["corrective_actions"]
    assert "0.00" in str(summary["periods"]["this_month"]["ledger_totals"]["verified_received_inr"])


def test_periods_use_verified_payment_timestamps(store):
    store.record_payment("old_month", _paise(50000), {"amount_inr": 500}, "2026-11-30T10:00:00+00:00")
    store.record_payment("today", _paise(1000), {"amount_inr": 10}, "2026-12-30T10:00:00+00:00")
    store.record_payment("month_early", _paise(29000), {"amount_inr": 290}, "2026-12-01T10:00:00+00:00")
    summary = build_summary(store, AuthoritativeFinancialLedger(), NOW).to_dict()
    assert summary["periods"]["today"]["revenue"]["actual_inr"] == 1000
    assert summary["periods"]["this_month"]["revenue"]["actual_inr"] == 30000
    assert summary["periods"]["this_month"]["revenue"]["on_target"] is True
    assert summary["periods"]["today"]["revenue"]["on_target"] is True


def test_expenses_reduce_net_but_not_revenue(store):
    store.record_payment("p1", _paise(30000), {"amount_inr": 300}, "2026-12-15T10:00:00+00:00")
    store.record_expense("hosting", "server", _paise(2000), "2026-12-16T10:00:00+00:00")
    summary = build_summary(store, AuthoritativeFinancialLedger(), NOW).to_dict()
    month = summary["periods"]["this_month"]
    assert month["revenue"]["actual_inr"] == 30000
    assert month["expenses_inr"] == 2000
    assert month["net_inr"] == 28000


def test_target_update_persists_and_is_validated(store):
    store.set_setting("revenue_targets", normalize_targets({"monthly_revenue_target_inr": 50000}))
    summary = build_summary(store, AuthoritativeFinancialLedger(), NOW).to_dict()
    assert summary["targets"]["monthly_revenue_target_inr"] == 50000
    assert summary["periods"]["this_month"]["revenue"]["gap_inr"] == -50000
    with pytest.raises(ValueError):
        normalize_targets({"unknown_key": 1})
    with pytest.raises(ValueError):
        normalize_targets({"monthly_revenue_target_inr": 0})