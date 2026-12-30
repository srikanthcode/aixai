"""Configurable revenue targets and verified period variance.

Targets are founder-owned and persisted in the company settings table.
All "actual" figures are derived from verified Razorpay payments and
recorded expenses; pipeline, quotes, and estimates are never counted as
revenue. Periods are scoped in UTC by ``verified_at`` / ``created_at``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

DEFAULT_TARGETS: Dict[str, Any] = {
    "daily_revenue_target_inr": 1000,
    "monthly_revenue_target_inr": 30000,
    "monthly_operating_budget_inr": 0,
    "average_monthly_revenue_per_customer_inr": 499,
    "assumed_conversion_percent": 5,
    "required_paying_customers": 61,
    "estimated_qualified_visitors": 1220,
}

ALLOWED_KEYS = frozenset(DEFAULT_TARGETS)


def _to_int(value: Any, name: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if number < 0:
        raise ValueError(f"{name} cannot be negative")
    return number


def normalize_targets(raw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Merge partial updates over defaults and validate every value."""
    merged = dict(DEFAULT_TARGETS)
    if raw:
        unknown = set(raw) - ALLOWED_KEYS
        if unknown:
            raise ValueError(f"unknown target keys: {sorted(unknown)}")
        for key, value in raw.items():
            merged[key] = _to_int(value, key)
    if merged["monthly_revenue_target_inr"] == 0:
        raise ValueError("monthly_revenue_target_inr must be greater than zero")
    if merged["average_monthly_revenue_per_customer_inr"] == 0:
        raise ValueError("average_monthly_revenue_per_customer_inr must be greater than zero")
    if not 0 < merged["assumed_conversion_percent"] <= 100:
        raise ValueError("assumed_conversion_percent must be between 1 and 100")
    return merged


def _parse_time(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _next_month_start(moment: datetime) -> datetime:
    if moment.month == 12:
        return datetime(moment.year + 1, 1, 1, tzinfo=timezone.utc)
    return datetime(moment.year, moment.month + 1, 1, tzinfo=timezone.utc)


def _period_totals(
    payments: List[Dict[str, Any]],
    expenses: List[Dict[str, Any]],
    now: datetime,
) -> Dict[str, Dict[str, int]]:
    """Sum verified payments and expenses for today and the current UTC month."""
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_end = _next_month_start(month_start)
    totals = {
        "revenue": {"day": 0, "month": 0},
        "expenses": {"day": 0, "month": 0},
    }

    for payment in payments:
        when = _parse_time(payment.get("verified_at"))
        if when is None:
            continue
        amount = int(payment.get("amount_paise", 0))
        if when.date() == now.date():
            totals["revenue"]["day"] += amount
        if month_start <= when < month_end:
            totals["revenue"]["month"] += amount

    for expense in expenses:
        when = _parse_time(expense.get("created_at"))
        if when is None:
            continue
        amount = int(expense.get("amount_paise", 0))
        if when.date() == now.date():
            totals["expenses"]["day"] += amount
        if month_start <= when < month_end:
            totals["expenses"]["month"] += amount

    return totals


def _variance(actual_inr: float, target_inr: int) -> Dict[str, Any]:
    target = float(target_inr)
    gap = round(actual_inr - target, 2)
    progress = min(100.0, max(0.0, (actual_inr / target * 100.0))) if target > 0 else 100.0
    return {
        "target_inr": target,
        "actual_inr": round(actual_inr, 2),
        "gap_inr": gap,
        "progress_percent": round(progress, 2),
        "on_target": gap >= 0,
    }


def _customer_math(targets: Dict[str, Any], monthly_revenue_inr: float) -> Dict[str, Any]:
    arpu = float(targets["average_monthly_revenue_per_customer_inr"])
    required = int(targets["required_paying_customers"])
    implied = round(monthly_revenue_inr / arpu, 2) if arpu > 0 else 0.0
    customers_gap = max(0, required - int(math.floor(implied))) if monthly_revenue_inr > 0 else required
    conversion = float(targets["assumed_conversion_percent"]) / 100.0
    visitors_needed = int(math.ceil(customers_gap / conversion)) if conversion > 0 else None
    return {
        "arpu_inr": arpu,
        "required_paying_customers": required,
        "implied_paying_customers_estimate": implied,
        "customer_gap_estimate": customers_gap,
        "assumed_conversion_percent": targets["assumed_conversion_percent"],
        "qualified_visitors_needed_estimate": visitors_needed,
        "configured_qualified_visitors": int(targets["estimated_qualified_visitors"]),
    }


def _actions(variances: List[Dict[str, Any]], customers: Dict[str, Any]) -> List[Dict[str, Any]]:
    actions: List[Dict[str, Any]] = []
    if not variances:
        return actions
    biggest = min(variances, key=lambda item: item["gap_inr"])
    if biggest["gap_inr"] < 0:
        actions.append(
            {
                "priority": 1,
                "action": "Close the verified revenue gap with the highest-impact authorized acquisition or conversion experiment.",
                "basis": f"{biggest['gap_inr']:,.2f} INR below the {biggest['period']} target.",
            }
        )
    if customers["customer_gap_estimate"] > 0:
        actions.append(
            {
                "priority": 2,
                "action": "Generate qualified demand and measure activation before increasing spend.",
                "basis": (
                    f"{customers['customer_gap_estimate']} additional paying customers implied; "
                    f"about {customers['qualified_visitors_needed_estimate']} qualified visitors at the "
                    f"assumed {customers['assumed_conversion_percent']}% conversion."
                ),
            }
        )
    if not actions:
        actions.append(
            {
                "priority": 99,
                "action": "Maintain verified reporting and continue authorized growth experiments.",
                "basis": "Current period is at or above target.",
            }
        )
    return actions


@dataclass
class TargetSummary:
    targets: Dict[str, Any]
    periods: Dict[str, Any]
    actions: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "targets": self.targets,
            "periods": self.periods,
            "corrective_actions": self.actions,
        }


def build_summary(
    store: Any,
    ledger: Any,
    now: Optional[datetime] = None,
) -> TargetSummary:
    """Build a truthful targets/variance view from persisted verified records."""
    now = now or datetime.now(timezone.utc)
    targets = normalize_targets(store.get_setting("revenue_targets"))
    totals = _period_totals(store.load_payments(), store.load_expenses(), now)

    def inr(paise: int) -> float:
        return round(paise / 100.0, 2)

    periods: Dict[str, Any] = {}
    for label, revenue_key, expense_key, target_key in (
        ("today", "day", "day", "daily_revenue_target_inr"),
        ("this_month", "month", "month", "monthly_revenue_target_inr"),
    ):
        revenue_inr = inr(totals["revenue"][revenue_key])
        expenses_inr = inr(totals["expenses"][expense_key])
        variance = _variance(revenue_inr, int(targets[target_key]))
        variance["period"] = label
        periods[label] = {
            "period": label,
            "revenue": variance,
            "expenses_inr": expenses_inr,
            "operating_budget_inr": float(targets["monthly_operating_budget_inr"]),
            "net_inr": round(revenue_inr - expenses_inr, 2),
        }

    monthly_revenue = periods["this_month"]["revenue"]["actual_inr"]
    periods["this_month"]["customers"] = _customer_math(targets, monthly_revenue)
    periods["this_month"]["ledger_totals"] = ledger.summary()

    actions = _actions(
        [periods["today"]["revenue"], periods["this_month"]["revenue"]],
        periods["this_month"]["customers"],
    )
    return TargetSummary(targets=targets, periods=periods, actions=actions)