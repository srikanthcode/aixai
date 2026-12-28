"""24/7 event-driven scheduler engine (spec Section 12/21/35).

Design principles:
- Deterministic scheduled jobs and event subscribers — never continuous
  AI inference. Jobs run only when their interval elapses or a meaningful
  event arrives.
- Every job records its last run, status, and result so the founder can
  inspect real operational history.
- Jobs are async callables returning JSON-serializable result dicts.
"""
from __future__ import annotations

import asyncio
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

MAX_EVENT_LOG = 500


@dataclass
class ScheduledJob:
    name: str
    interval_seconds: float
    fn: Callable[[], Any]
    description: str = ""
    last_run_at: Optional[float] = None
    last_status: str = "never_run"  # never_run | ok | error
    last_result: Optional[Dict[str, Any]] = None
    run_count: int = 0
    enabled: bool = True


@dataclass
class SchedulerEngine:
    clock: Callable[[], float] = time.time
    jobs: Dict[str, ScheduledJob] = field(default_factory=dict)
    events: List[Dict[str, Any]] = field(default_factory=list)
    _subscribers: Dict[str, List[Callable[[Dict[str, Any]], Any]]] = field(
        default_factory=dict, repr=False
    )
    _loop_task: Optional[asyncio.Task] = field(default=None, repr=False)

    # -- registration ----------------------------------------------------
    def register(
        self,
        name: str,
        interval_seconds: float,
        fn: Callable[[], Any],
        description: str = "",
    ) -> ScheduledJob:
        job = ScheduledJob(
            name=name, interval_seconds=interval_seconds, fn=fn, description=description
        )
        self.jobs[name] = job
        return job

    def subscribe(self, event_type: str, handler: Callable[[Dict[str, Any]], Any]) -> None:
        self._subscribers.setdefault(event_type, []).append(handler)

    # -- events ----------------------------------------------------------
    def emit(self, event_type: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Dispatch a meaningful event to subscribers and log it."""
        event = {
            "id": f"evt-{len(self.events) + 1}",
            "type": event_type,
            "payload": payload or {},
            "at": self.clock(),
        }
        self.events.append(event)
        if len(self.events) > MAX_EVENT_LOG:
            self.events = self.events[-MAX_EVENT_LOG:]

        for handler in self._subscribers.get(event_type, []):
            try:
                handler(event)
            except Exception as exc:  # subscriber failure must not break emit
                event.setdefault("handler_errors", []).append(str(exc))
        return event

    # -- job execution ---------------------------------------------------
    async def run_job(self, name: str) -> Dict[str, Any]:
        job = self.jobs.get(name)
        if job is None:
            return {"job": name, "status": "not_found"}
        if not job.enabled:
            return {"job": name, "status": "disabled"}

        started = self.clock()
        try:
            result = job.fn()
            if asyncio.iscoroutine(result):
                result = await result
            job.last_status = "ok"
            job.last_result = result if isinstance(result, dict) else {"result": str(result)}
        except Exception as exc:
            job.last_status = "error"
            job.last_result = {"error": str(exc), "traceback": traceback.format_exc()[-1200:]}
        job.last_run_at = started
        job.run_count += 1
        return {"job": name, "status": job.last_status, "result": job.last_result}

    def due_jobs(self) -> List[str]:
        now = self.clock()
        return [
            job.name
            for job in self.jobs.values()
            if job.enabled
            and (job.last_run_at is None or now - job.last_run_at >= job.interval_seconds)
        ]

    async def run_due(self) -> List[Dict[str, Any]]:
        """Run every job whose interval has elapsed. Cheap and deterministic."""
        return [await self.run_job(name) for name in self.due_jobs()]

    # -- background loop -------------------------------------------------
    async def start(self, tick_seconds: float = 5.0) -> None:
        if self._loop_task is not None:
            return

        async def _loop() -> None:
            while True:
                await asyncio.sleep(tick_seconds)
                try:
                    await self.run_due()
                except Exception:
                    pass  # never let one bad tick kill the 24/7 loop

        self._loop_task = asyncio.create_task(_loop())
        # Run due jobs immediately so a fresh process is never idle-blind.
        await self.run_due()

    async def stop(self) -> None:
        if self._loop_task is not None:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass
            self._loop_task = None

    # -- introspection ---------------------------------------------------
    def status(self) -> Dict[str, Any]:
        now = self.clock()
        return {
            "running": self._loop_task is not None,
            "jobs": [
                {
                    "name": job.name,
                    "description": job.description,
                    "interval_seconds": job.interval_seconds,
                    "enabled": job.enabled,
                    "run_count": job.run_count,
                    "last_status": job.last_status,
                    "last_run_at": job.last_run_at,
                    "seconds_since_last_run": (
                        round(now - job.last_run_at, 1) if job.last_run_at else None
                    ),
                    "last_result": job.last_result,
                }
                for job in self.jobs.values()
            ],
            "recent_events": self.events[-20:],
            "event_count": len(self.events),
        }
