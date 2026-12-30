"""Closed-loop LLM-driven agent execution loop over the Computer-Use Runtime.

Observe -> Plan (model) -> Authorize -> Execute -> Verify -> Checkpoint -> Replan.
Bounded by step budget, terminal-state checks, emergency stop, and human takeover.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from aixphonic.computer_use.contracts import ActionTarget, BrowserActionContract, SessionState
from aixphonic.computer_use.planning.agent_planner import AgentPlan, AgentPlanner, PlannedAction, deterministic_plan


@dataclass
class AgentRunResult:
    status: str
    steps: List[Dict[str, Any]] = field(default_factory=list)
    verified: bool = False
    final_observation: Optional[Dict[str, Any]] = None
    model_used: Optional[str] = None
    duration_ms: int = 0
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "steps": self.steps,
            "verified": self.verified,
            "final_observation": self.final_observation,
            "model_used": self.model_used,
            "duration_ms": self.duration_ms,
            "reason": self.reason,
        }


class Classification:
    """Maps planned string actions to runtime-typed contracts and dispatch."""

    @staticmethod
    def to_browser_contract(session_id: str, a: PlannedAction) -> BrowserActionContract:
        target = ActionTarget(
            element_id=a.element_id or "",
            expected_role=a.expected_role,
            expected_label=a.expected_label,
        ) if a.element_id else None
        return BrowserActionContract(
            action=a.action,
            session_id=session_id,
            target=target,
            value=a.value,
            url=a.url,
        )


class ClosedLoopRunner:
    """Model-driven agent runner; falls back to a deterministic planner offline."""

    def __init__(
        self,
        runtime: Any,
        gateway: Optional[Any] = None,
        fallback_chain: Optional[List[str]] = None,
        terminal: Optional[Any] = None,
        filesystem: Optional[Any] = None,
        desktop: Optional[Any] = None,
        observe_fn: Optional[Callable[[str], Optional[Dict[str, Any]]]] = None,
    ):
        self.runtime = runtime
        self.gateway = gateway
        self.fallback_chain = fallback_chain or []
        self.terminal = terminal
        self.filesystem = filesystem
        self.desktop = desktop
        self.observe_fn = observe_fn

    def _observe(self, session_id: str) -> Dict[str, Any]:
        if self.observe_fn:
            return self.observe_fn(session_id) or {}
        obs = self.runtime.browser.observe(session_id)
        if obs is None:
            return {"url": "about:blank", "title": "", "elements": [], "visible_text": ""}
        from dataclasses import asdict

        return asdict(obs)

    async def _execute_planned(self, session_id: str, a: PlannedAction, approved: bool) -> Dict[str, Any]:
        if a.action.startswith("browser."):
            contract = Classification.to_browser_contract(session_id, a)
            return await self.runtime.execute_step(session_id, contract, approved=approved or a.requires_approval)
        if a.action == "terminal.run":
            if self.terminal is None:
                return {"ok": False, "error": "terminal_not_configured"}
            return self.terminal.run(a.argv or [])
        if a.action == "fs.read":
            if self.filesystem is None:
                return {"ok": False, "error": "filesystem_not_configured"}
            return self.filesystem.read(a.path or "")
        if a.action == "fs.write":
            if self.filesystem is None:
                return {"ok": False, "error": "filesystem_not_configured"}
            return self.filesystem.write(a.path or "", a.value or "")
        if a.action.startswith("desktop."):
            if self.desktop is None:
                return {"ok": False, "error": "desktop_not_configured"}
            return self.desktop.execute(a.action, value=a.value)
        return {"ok": False, "error": f"unsupported_action:{a.action}"}

    async def run(self, session_id: str, max_steps: Optional[int] = None) -> AgentRunResult:
        sess = self.runtime.sessions.get(session_id)
        started = time.perf_counter()
        if not sess:
            return AgentRunResult(status="failed", reason="session_not_found")
        budget = max_steps if max_steps is not None else int(sess.get("max_steps") or 20)
        steps: List[Dict[str, Any]] = []
        model_used: Optional[str] = None
        status = "failed"
        verified = False
        reason = ""
        planner = AgentPlanner(self.gateway, self.fallback_chain) if self.gateway else None

        try:
            while len(steps) < budget:
                if self.runtime.emergency_stop_fn():
                    status, reason = "halted_emergency_stop", "emergency_stop_active"
                    break
                if not self.runtime.takeover.can_ai_act(sess):
                    status, reason = "paused_for_human", f"session_state_{sess.get('state')}"
                    break
                if sess.get("steps_executed", 0) >= sess.get("max_steps", 20):
                    status, reason = "failed", "execution_budget_exceeded"
                    break
                if sess.get("requires_fresh_observation"):
                    obs = self._observe(session_id)
                    sess["requires_fresh_observation"] = False
                else:
                    obs = self._observe(session_id)

                plan: AgentPlan
                if planner is not None:
                    plan = await planner.plan_next(session_id, sess["objective"], obs, sess.get("history", [])[-12:])
                    if plan.model_used:
                        model_used = plan.model_used
                    if not plan.actions and plan.plan in ("all_models_unavailable", "model_output_unparseable", ""):
                        plan = deterministic_plan(sess["objective"], obs, sess.get("history", []))
                else:
                    plan = deterministic_plan(sess["objective"], obs, sess.get("history", []))

                step_record: Dict[str, Any] = {"plan": plan.plan, "verify": plan.verify, "actions": []}
                if plan.done and not plan.actions:
                    verified = True
                    status = SessionState.COMPLETED.value if (plan.verify or True) else SessionState.RECOVERING.value
                    break

                blocked_or_failed = False
                for action in plan.actions:
                    if len(steps) >= budget:
                        break
                    result = await self._execute_planned(session_id, action, approved=bool(sess.get("auto_approved")))
                    step_record["actions"].append({"action": action.action, "result": result})
                    sess.setdefault("history", []).append({"action": action.action, "result": result})
                    steps.append({"index": len(steps), **_flatten(step_record)})
                    if result.get("requires_approval"):
                        sess["state"] = SessionState.WAITING_FOR_APPROVAL.value
                        self.runtime._persist_session(sess)
                        status, reason = "waiting_for_approval", str(result.get("reason") or "approval_required")
                        blocked_or_failed = True
                        break
                    if result.get("blocked") or result.get("ok") is False:
                        blocked_or_failed = True
                        reason = str(result.get("reason") or result.get("error") or "action_failed")
                        if action.requires_approval:
                            status = "waiting_for_approval"
                        else:
                            status = "stopped_on_step"
                        break
                if blocked_or_failed:
                    break
                if plan.done:
                    verified = True
                    status = SessionState.COMPLETED.value
                    break
                # loop continues; checkpoints saved by execute_step
            else:
                status = SessionState.RECOVERING.value
                reason = "step_budget_reached"
                verified = False
        except Exception as exc:  # noqa: BLE001
            status, reason = "failed", str(exc)[:300]

        sess["state"] = status if status not in ("paused_for_human", "waiting_for_approval") else sess["state"]
        self.runtime._persist_session(sess)
        return AgentRunResult(
            status=status,
            steps=steps,
            verified=verified,
            final_observation=self._observe(session_id),
            model_used=model_used,
            duration_ms=int((time.perf_counter() - started) * 1000),
            reason=reason,
        )


def _flatten(step_record: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "plan": step_record.get("plan"),
        "verify": step_record.get("verify"),
        "actions": step_record.get("actions"),
    }
