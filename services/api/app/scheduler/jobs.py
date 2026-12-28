"""Concrete scheduler jobs and event subscribers for Aixphonic.

All jobs are deterministic over verified records. The only job that may call
a model (strategic review) is gated: it runs only when the company snapshot
materially changed, so the company never burns tokens idly (spec Section 7/35).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Optional

IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def _now_ist() -> datetime:
    return datetime.now(IST)


class CompanyJobs:
    """Job implementations bound to live application state."""

    def __init__(
        self,
        state: Dict[str, Any],
        memory: Any,
        gateway: Any,
        snapshot_fn: Callable[[], Dict[str, Any]],
        strategic_analyzer: Any,
        strategic_planner: Optional[Any] = None,
    ):
        self.state = state
        self.memory = memory
        self.gateway = gateway
        self.snapshot_fn = snapshot_fn
        self.strategic_analyzer = strategic_analyzer
        self.strategic_planner = strategic_planner
        self._last_strategic_fingerprint: Optional[str] = None

    # -- deterministic jobs (no tokens) ----------------------------------
    def company_health_check(self) -> Dict[str, Any]:
        """Every minute: verify core state is coherent."""
        snapshot = self.snapshot_fn()
        issues = []
        if snapshot["emergency_stop"]:
            issues.append("emergency_stop_active")
        if snapshot["deferred_task_count"] > 0:
            issues.append(f"{snapshot['deferred_task_count']}_tasks_deferred")
        return {
            "at": _now_ist().isoformat(),
            "snapshot": snapshot,
            "issues": issues,
            "healthy": len(issues) == 0,
        }

    def model_health_check(self) -> Dict[str, Any]:
        """Every 5 min: provider configuration + circuit breaker state (no tokens)."""
        providers = {}
        for name, cfg in self.gateway.providers.items():
            providers[name] = {
                "base_url": cfg.get("base_url"),
                "api_key_configured": bool(cfg.get("api_key")),
            }
        open_circuits = [
            key
            for key, count in getattr(self.gateway.circuit_breaker, "failures", {}).items()
            if count >= getattr(self.gateway.circuit_breaker, "failure_threshold", 3)
        ]
        return {
            "at": _now_ist().isoformat(),
            "providers": providers,
            "open_circuits": open_circuits,
            "all_providers_configured": all(
                p["api_key_configured"] for p in providers.values()
            ),
        }

    def revenue_monitor(self) -> Dict[str, Any]:
        """Every hour: verified revenue vs pending, strictly from records."""
        snapshot = self.snapshot_fn()
        return {
            "at": _now_ist().isoformat(),
            "verified_revenue_inr": snapshot["verified_revenue_inr"],
            "webhooks_verified": len(self.state.get("processed_webhooks", set())),
            "note": "verified = signature-checked Razorpay webhooks only",
        }

    def daily_report(self) -> Dict[str, Any]:
        """Once a day: founder report built ONLY from genuine operational records."""
        snapshot = self.snapshot_fn()
        tasks = self.state.get("tasks", [])
        by_status: Dict[str, int] = {}
        for t in tasks:
            by_status[t.get("status", "unknown")] = by_status.get(t.get("status", "unknown"), 0) + 1

        prefs = {
            item["key"]: item["value"]
            for item in self.memory.list_category("founder_preferences")
        }

        report = {
            "date": _now_ist().strftime("%Y-%m-%d"),
            "generated_at": _now_ist().isoformat(),
            "verified_revenue_inr": snapshot["verified_revenue_inr"],
            "tasks_total": len(tasks),
            "tasks_by_status": by_status,
            "employees": snapshot["employees_count"],
            "products": snapshot["product_count"],
            "leads": snapshot["lead_count"],
            "pending_approvals": snapshot["pending_approvals"],
            "founder_preferences": prefs,
            "data_sources": "live state + persistent memory; no estimates",
        }
        # Persist so the founder can read yesterday's report later.
        self.memory.set("reports", f"daily_{report['date']}", report)
        return report

    # -- the single gated model job --------------------------------------
    async def strategic_review(self) -> Dict[str, Any]:
        """Every 15 min: run the Strategic Brain ONLY on material change.

        Fingerprint the snapshot; if nothing meaningful changed since the last
        review, return without any model call (resource-efficient architecture).
        """
        snapshot = self.snapshot_fn()
        analysis = self.strategic_analyzer.analyze_snapshot(snapshot)
        fingerprint = json.dumps(
            {"s": snapshot, "f": sorted(analysis["findings"])}, sort_keys=True, default=str
        )

        if fingerprint == self._last_strategic_fingerprint:
            return {
                "at": _now_ist().isoformat(),
                "skipped": True,
                "reason": "no_material_change",
                "model_called": False,
            }

        self._last_strategic_fingerprint = fingerprint
        result: Dict[str, Any] = {
            "at": _now_ist().isoformat(),
            "skipped": False,
            "analysis": analysis,
            "model_called": False,
        }

        # Only escalate to a model when there is real work to plan for.
        if self.strategic_planner is not None and (
            analysis["findings"] or analysis["opportunities"]
        ):
            plan, model_used, deferred = await self.strategic_planner.plan(
                "Autonomous scheduled strategic review", snapshot
            )
            result["model_called"] = model_used is not None
            result["plan"] = plan
            result["model_used"] = model_used
            result["deferred"] = deferred

        self.memory.set("strategic", "last_review", result)
        return result


class EventSubscribers:
    """Reactive handlers for meaningful business events (spec Section 21)."""

    def __init__(self, state: Dict[str, Any], memory: Any, emit: Callable[[str, Dict], Any]):
        self.state = state
        self.memory = memory
        self.emit = emit

    def on_payment_received(self, event: Dict[str, Any]) -> None:
        payload = event.get("payload", {})
        # Record the verified payment in persistent financial memory.
        history = self.memory.get("finance", "verified_payments") or []
        history.append(payload)
        self.memory.set("finance", "verified_payments", history)
        # Escalate: a real payment always warrants a founder notification.
        self.emit(
            "founder_notification",
            {"kind": "payment", "amount_inr": payload.get("amount_inr", 0.0)},
        )

    def on_task_failed(self, event: Dict[str, Any]) -> None:
        payload = event.get("payload", {})
        failures = self.memory.get("operations", "task_failures") or []
        failures.append(payload)
        # Keep the last 100 failure records.
        self.memory.set("operations", "task_failures", failures[-100:])
        self.emit(
            "founder_notification",
            {"kind": "task_failure", "task_id": payload.get("task_id")},
        )

    def on_founder_instruction(self, event: Dict[str, Any]) -> None:
        payload = event.get("payload", {})
        instructions = self.memory.get("founder", "instruction_log") or []
        instructions.append(payload)
        self.memory.set("founder", "instruction_log", instructions[-200:])


def register_all(engine: Any, jobs: CompanyJobs, subscribers: EventSubscribers) -> None:
    """Wire every job and event subscription with the suggested cadence."""
    # Scheduled jobs (spec Section 19 suggested schedule)
    engine.register("company_health_check", 60, jobs.company_health_check,
                    "Core state coherence check")
    engine.register("model_health_check", 300, jobs.model_health_check,
                    "Provider config + circuit breaker state")
    engine.register("revenue_monitor", 3600, jobs.revenue_monitor,
                    "Verified revenue from payment records")
    engine.register("strategic_review", 900, jobs.strategic_review,
                    "Gated Strategic Brain review (only on material change)")
    engine.register("daily_report", 86400, jobs.daily_report,
                    "Founder report from genuine records")

    # Event-driven reactions
    engine.subscribe("payment_received", subscribers.on_payment_received)
    engine.subscribe("task_failed", subscribers.on_task_failed)
    engine.subscribe("founder_instruction", subscribers.on_founder_instruction)
