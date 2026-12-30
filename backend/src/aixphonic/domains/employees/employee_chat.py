"""Employee chat service: human-like natural conversation with any AI employee at Aixphonic.

Routes each message through the employee's persona, answers status/finance
questions from live records, and optionally consults the model gateway so the
reply is genuinely produced by the employee's assigned model (with fallback).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from aixphonic.agents.persona import PersonaEngine, profile_for


class EmployeeChatService:
    """Binds employee profiles, live records, and the model gateway together."""

    def __init__(
        self,
        gateway: Any,
        memory: Any,
        record_audit: Any,
        snapshot_fn: Any,
        run_goal_fn: Any = None,
    ):
        self.gateway = gateway
        self.memory = memory
        self.record_audit = record_audit
        self.snapshot_fn = snapshot_fn
        self.run_goal_fn = run_goal_fn
        self.persona = PersonaEngine(memory=memory, record_audit=record_audit)

    def _snapshot_text(self) -> str:
        try:
            snap = self.snapshot_fn() or {}
            return (
                f"Verified revenue: INR {snap.get('verified_revenue_inr', 0.0)}; "
                f"tasks: {snap.get('task_count', 0)}; "
                f"pending approvals: {snap.get('pending_approvals', 0)}; "
                f"products: {snap.get('product_count', 0)}; "
                f"leads: {snap.get('lead_count', 0)}."
            )
        except Exception:
            return "Company records unavailable right now."

    async def chat(self, employee_id: str, message: str) -> Dict[str, Any]:
        profile = profile_for(employee_id)
        low = message.lower()
        snapshot = self._snapshot_text()
        self.persona.record_message(employee_id, "in", message)

        # A real work instruction: run an actual goal/task, not just chatter.
        if self.run_goal_fn is not None and any(
            w in low for w in ("run", "do", "execute", "build", "research", "deploy", "fix", "make", "create")
        ):
            try:
                result = await self.run_goal_fn(employee_id, profile, message)
                return {
                    "employee_id": employee_id,
                    "name": profile.name,
                    "role": profile.role,
                    "reply": result.get("reply", ""),
                    "action_taken": result.get("action_taken", False),
                    "task_id": result.get("task_id"),
                    "detail": result.get("detail", {}),
                }
            except Exception as exc:  # noqa: BLE001
                return {
                    "employee_id": employee_id,
                    "name": profile.name,
                    "role": profile.role,
                    "reply": f"I hit an execution error on that one. Here's what happened: {str(exc)[:200]}",
                    "action_taken": False,
                }

        # Fast deterministic paths for social/role/status messages: instant, no tokens.
        import re as _re

        fast = bool(
            _re.match(r"^(hi|hey|hello|yo|oi|morning|afternoon|evening|sup|what'?s up|whats up|good (morning|afternoon|evening))\b", low)
            or any(w in low for w in ("who are you", "what do you do", "your role", "your job", "status", "thank", "thanks"))
        )
        reply = "" if fast else await self._model_reply(profile, message, snapshot)
        if not reply:
            reply = self.persona.compose_reply(
                profile,
                message,
                context=snapshot if ("status" in low or "how" in low) else "",
            )
        self.persona.record_message(employee_id, "out", reply)

        return {
            "employee_id": employee_id,
            "name": profile.name,
            "role": profile.role,
            "reply": reply,
        }

    async def _model_reply(self, profile, message: str, snapshot: str) -> str:
        if self.gateway is None:
            return ""
        chain = profile.fallback_chain or [profile.model]
        system = (
            f"You are {profile.name}, the {profile.role} at Aixphonic, an autonomous AI software company.\n"
            f"Personality: {profile.personality}. Reply in the language the founder used (Tamil, English, or mixed).\n"
            f"Always be a natural, warm human colleague. Use ONLY verified company records; never invent numbers.\n"
            f"Live verified snapshot: {snapshot}"
        )
        try:
            result = await self.gateway.chat_completion(
                messages=[{"role": "system", "content": system}, {"role": "user", "content": message}],
                fallback_chain=chain,
                max_tokens=500,
            )
        except Exception:
            return ""
        if result.get("deferred"):
            return ""
        choices = result.get("choices") or []
        content = (choices[0].get("message") or {}).get("content") if choices else ""
        return (content or "").strip()
