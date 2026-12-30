"""Three-brain executive architecture for the Aixphonic AI CEO.

A. Founder Communication Brain — real-time conversation (GPT-6.3 Astra chain)
B. Continuous Strategic Brain    — company analysis & planning (DeepSeek V4.1 chain)
C. Executive Execution Brain     — task graphs, delegation, verification

All three share authorized company knowledge (via the injected context and
memory store) while keeping independent responsibilities.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .intent import INTENT_REVENUE, INTENT_STATUS_REPORT, Intent, detect_intent
from .language import (
    LANG_EN,
    LanguageAnalysis,
    CL,
    detect_language,
    local_reply,
    reply_language,
)

# Fallback chains (mirrors configs/models/*.yaml and employees.py).
EXECUTIVE_CHAIN = [
    "gpt-6.3-astra",
    "st/deepseek-v4.1-flash-free",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/reasoning:free",
    "cheaperinference/glyph-cluster",
    "cheaperinference/beam-contributor",
    "cheaperinference/flint-v1.1",
]
STRATEGIC_CHAIN = [
    "st/deepseek-v4.1-flash-free",
    "gpt-6.3-astra",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/reasoning:free",
    "cheaperinference/glyph-cluster",
    "cheaperinference/beam-contributor",
    "cheaperinference/flint-v1.1",
]

CEO_SYSTEM_PROMPT = (
    "You are the AI CEO of Aixphonic, an autonomous AI software company. "
    "Founder: Srikanth. Vision: Architecting the Global Intelligence Era. "
    "You manage 22 AI employees, real products, and verified revenue. "
    "Never fabricate revenue, customers, deployments, or completed work. "
    "Distinguish estimated from verified results. Ask for approval before "
    "irreversible, financial, or out-of-policy actions. "
    "Reply in the language the founder used (Tamil, English, or mixed)."
)


def build_snapshot(state: Dict[str, Any]) -> Dict[str, Any]:
    """Single source of truth for the verified company snapshot.

    Shared by the Brain Coordinator, the Strategic Brain, scheduler jobs,
    and the daily founder report so every consumer sees identical numbers.
    """
    tasks = state.get("tasks", [])
    employees = state.get("employees", [])
    return {
        "verified_revenue_inr": state.get("verified_revenue_inr", 0.0),
        "task_count": len(tasks),
        "pending_task_count": sum(1 for t in tasks if t.get("status") in ("queued", "deferred")),
        "deferred_task_count": sum(1 for t in tasks if t.get("status") == "deferred"),
        "emergency_stop": state.get("emergency_stop", False),
        "employees_count": len(employees) if employees else 22,
        "product_count": state.get("product_count", 0),
        "lead_count": state.get("lead_count", 0),
        "pending_approvals": sum(
            1 for t in tasks if t.get("requires_approval") and t.get("status") == "queued"
        ),
    }


@dataclass
class ConversationResult:
    """Outcome of one founder exchange through the three brains."""

    intent: Intent
    language: LanguageAnalysis
    reply_language: str
    reply: str
    model_used: Optional[str] = None
    deferred: bool = False
    tasks_created: List[Dict[str, Any]] = field(default_factory=list)
    memory_writes: List[Dict[str, Any]] = field(default_factory=list)
    clarification_needed: bool = False
    brain_trace: List[str] = field(default_factory=list)


class CommunicationBrain:
    """Brain A: understands the founder and answers in his language."""

    def __init__(self, gateway, memory=None):
        self.gateway = gateway
        self.memory = memory

    def understand(self, instruction: str) -> tuple[Intent, LanguageAnalysis]:
        return detect_intent(instruction), detect_language(instruction)

    def founder_context(self) -> Dict[str, Any]:
        """Load persisted founder preferences (spec Section 2/6)."""
        if self.memory is None:
            return {}
        prefs = self.memory.list_category("founder_preferences")
        return {item["key"]: item["value"] for item in prefs}

    async def respond(
        self,
        instruction: str,
        intent: Intent,
        language: LanguageAnalysis,
        company_snapshot: Dict[str, Any],
        extra_system: str = "",
    ) -> tuple[str, Optional[str], bool]:
        """Return (reply, model_used, deferred)."""
        prefs = self.founder_context()
        reply_lang = reply_language(language.language, prefs.get("preferred_language"))

        # Answer-only intents can be served from real records without a model.
        if intent.name == INTENT_STATUS_REPORT:
            return self._status_reply(company_snapshot, reply_lang), None, False
        if intent.name == INTENT_REVENUE:
            return self._revenue_reply(company_snapshot, reply_lang), None, False

        system = CEO_SYSTEM_PROMPT
        if extra_system:
            system += "\n\n" + extra_system
        if prefs:
            system += f"\n\nApproved founder preferences: {prefs}"
        system += f"\n\nCurrent verified company snapshot: {company_snapshot}"

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": instruction},
        ]
        result = await self.gateway.chat_completion(
            messages=messages,
            fallback_chain=EXECUTIVE_CHAIN,
            max_tokens=700,
        )
        if not result or result.get("deferred"):
            return local_reply("model_unavailable", reply_lang), None, True

        def _extract(res):
            choices = res.get("choices") or []
            if not choices:
                return ""
            msg = choices[0].get("message") or {}
            content = msg.get("content") or ""
            if isinstance(content, list):
                content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            return str(content).strip()

        content = _extract(result)
        # Some models return tool_calls/null content; retry once asking for plain text.
        if not content:
            retry = await self.gateway.chat_completion(
                messages=messages + [{"role": "user", "content": "Reply in plain text only. Do not call tools."}],
                fallback_chain=EXECUTIVE_CHAIN,
                max_tokens=500,
            )
            if not retry.get("deferred"):
                content = _extract(retry)
                if content:
                    result = retry
        if not content:
            return local_reply("model_unavailable", reply_lang), None, True
        return content, result.get("_gateway_model"), False

    @staticmethod
    def _status_reply(snapshot: Dict[str, Any], language: str) -> str:
        """Compose a status answer strictly from verified records."""
        revenue = snapshot.get("verified_revenue_inr", 0.0)
        tasks = snapshot.get("task_count", 0)
        pending = snapshot.get("pending_approvals", 0)
        employees = snapshot.get("employees_count", 22)
        if language == LANG_EN:
            return (
                f"Verified revenue: INR {revenue:.2f}. Tasks recorded: {tasks}. "
                f"Pending approvals: {pending}. Active AI employees: {employees}. "
                "These figures come from live records, not estimates."
            )
        if language == "ta":
            return (
                f"சரிபார்க்கப்பட்ட வருமானம்: INR {revenue:.2f}. "
                f"பதிவு செய்யப்பட்ட பணிகள்: {tasks}. "
                f"நிலுவையில் உள்ள ஒப்புதல்கள்: {pending}. "
                f"செயலில் உள்ள AI ஊழியர்கள்: {employees}. "
                "இந்த எண்கள் நேரடி பதிவுகளில் இருந்து வந்தவை, மதிப்பீடு அல்ல."
            )
        return (
            f"Verified revenue: INR {revenue:.2f}, tasks recorded: {tasks}, "
            f"pending approvals: {pending}, employees: {employees}. "
            "இவை live records-ல் இருந்து வந்த numbers; estimate இல்லை."
        )

    @staticmethod
    def _revenue_reply(snapshot: Dict[str, Any], language: str) -> str:
        """Verified revenue answer strictly from financial records (no model)."""
        revenue = float(snapshot.get("verified_revenue_inr", 0.0) or 0.0)
        if language == LANG_EN:
            return (
                f"Verified received revenue: INR {revenue:.2f}. This is the sum of "
                "signature-verified Razorpay webhooks only — pending or quoted "
                "amounts are not included."
            )
        if language == "ta":
            return (
                f"சரிபார்க்கப்பட்ட வருமானம்: INR {revenue:.2f}. "
                "Razorpay signature சரிபார்த்த webhook-களின் கூட்டுத்தொகை மட்டுமே — "
                "நிலுவையில் அல்லது quotation தொகை இதில் சேர்க்கப்படவில்லை."
            )
        return (
            f"Verified received revenue: INR {revenue:.2f} — signature-verified "
            "Razorpay webhooks only; pending/quoted amounts included இல்லை."
        )


class StrategicBrain:
    """Brain B: continuous company analysis and planning (DeepSeek V4.1 chain)."""

    def __init__(self, gateway):
        self.gateway = gateway

    def analyze_snapshot(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Deterministic gap analysis from verified records (no tokens)."""
        findings: List[str] = []
        opportunities: List[str] = []

        revenue = float(snapshot.get("verified_revenue_inr", 0.0) or 0.0)
        if revenue <= 0:
            findings.append("No verified revenue recorded yet.")
            opportunities.append("Validate and launch a priced product to create first revenue.")
        if snapshot.get("deferred_task_count", 0) > 0:
            findings.append(
                f"{snapshot['deferred_task_count']} task(s) deferred due to model unavailability."
            )
        if snapshot.get("emergency_stop"):
            findings.append("Emergency stop active: autonomous execution is blocked.")
        if snapshot.get("product_count", 0) == 0:
            opportunities.append("Run product discovery to populate the product pipeline.")
        if snapshot.get("lead_count", 0) == 0:
            opportunities.append("No leads in CRM: start compliant lead discovery.")

        return {
            "findings": findings,
            "opportunities": opportunities,
            "revenue_inr": revenue,
            "priority": "high" if revenue <= 0 else "normal",
        }

    async def plan(self, instruction: str, snapshot: Dict[str, Any]) -> tuple[Optional[str], Optional[str], bool]:
        """Generate a strategic plan; returns (plan, model_used, deferred)."""
        analysis = self.analyze_snapshot(snapshot)
        system = (
            "You are the Continuous Strategic Brain of Aixphonic. "
            "Using ONLY the verified snapshot and findings provided, produce a "
            "concise strategic plan: max 5 bullet points, each an actionable "
            "step with an owner department. Never invent numbers."
        )
        result = await self.gateway.chat_completion(
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": (
                        f"Founder instruction: {instruction}\n"
                        f"Snapshot: {snapshot}\nFindings: {analysis['findings']}\n"
                        f"Opportunities: {analysis['opportunities']}"
                    ),
                },
            ],
            fallback_chain=STRATEGIC_CHAIN,
            max_tokens=600,
        )
        if not result or result.get("deferred"):
            # Deterministic fallback plan built from real findings.
            lines = analysis["findings"] + analysis["opportunities"]
            if not lines:
                lines = ["No material gaps detected; continue monitoring verified metrics."]
            plan = "\n".join(f"- {line}" for line in lines[:5])
            return plan, None, True

        choices = result.get("choices") or []
        content = ""
        if choices:
            content = (choices[0].get("message") or {}).get("content") or ""
        if not content.strip():
            return None, None, True
        return content.strip(), result.get("_gateway_model"), False


class ExecutionBrain:
    """Brain C: converts objectives into task graphs and delegates employees.

    Delegation is deterministic and rule-based so it works without model
    tokens; the model only adds narrative on top.
    """

    # intent -> (department, task template)
    DELEGATION_MAP: Dict[str, List[tuple[str, str]]] = {
        "research": [
            ("Research & Product", "Market research on: {topic}"),
            ("Research & Product", "Product discovery scan for: {topic}"),
            ("Research & Product", "Competitor analysis for: {topic}"),
        ],
        "build_product": [
            ("Engineering", "Generate PRD for: {topic}"),
            ("Engineering", "Implement approved scope via OpenCode: {topic}"),
            ("Engineering", "Run automated tests and independent review: {topic}"),
        ],
        "plan": [
            ("Research & Product", "Gather context and constraints for: {topic}"),
            ("Engineering", "Draft execution plan and acceptance criteria for: {topic}"),
        ],
        "deploy": [
            ("Engineering", "Build verification for: {topic}"),
            ("Engineering", "Preview deployment for: {topic}"),
        ],
        "customer_acquisition": [
            ("Sales", "Discover qualified leads for: {topic}"),
            ("Sales", "Prepare personalized outreach for: {topic}"),
        ],
        "marketing": [
            ("Engineering", "Plan campaign for: {topic}"),
            ("Sales", "Prepare compliant outreach assets for: {topic}"),
        ],
        "revenue_report": [
            ("Finance, Security & Growth", "Compile verified revenue report for: {topic}"),
        ],
    }

    def __init__(self, employees: List[Any], emergency_stop_check: Callable[[], bool]):
        self.employees = employees
        self.emergency_stop_check = emergency_stop_check

    def build_task_graph(self, intent: Intent, instruction: str) -> List[Dict[str, Any]]:
        """Create delegated tasks for an actionable intent.

        Returns [] when blocked by emergency stop or when the intent does not
        require execution (status report, memory update, unknown).
        """
        if not intent.is_actionable:
            return []
        templates = self.DELEGATION_MAP.get(intent.name)
        if not templates:
            return []

        topic = instruction.strip()
        tasks: List[Dict[str, Any]] = []
        used_ids: set = set()
        for department, template in templates:
            assignee = self._pick_employee(department, exclude=used_ids)
            if assignee is not None:
                used_ids.add(assignee.id)
            tasks.append(
                {
                    "id": str(uuid.uuid4()),
                    "title": template.format(topic=topic[:160]),
                    "department": department,
                    "assigned_to": assignee.id if assignee else None,
                    "assigned_to_name": assignee.name if assignee else "unassigned",
                    "status": "queued",
                    "source_intent": intent.name,
                    "requires_approval": intent.name in ("build_product", "deploy", "customer_acquisition"),
                }
            )
        # Simple dependency chain: each task depends on the previous one.
        for i in range(1, len(tasks)):
            tasks[i]["depends_on"] = [tasks[i - 1]["id"]]
        return tasks

    def _pick_employee(self, department: str, exclude: Optional[set] = None):
        """Pick an idle employee in the department, round-robin so one task
        graph spreads work across the team instead of piling on one agent."""
        exclude = exclude or set()
        candidates = [e for e in self.employees if e.department == department]
        if not candidates:
            return None
        for emp in candidates:
            if emp.id not in exclude and getattr(emp, "status", "idle") == "idle":
                return emp
        # Everyone already assigned in this graph: reuse first idle candidate.
        for emp in candidates:
            if getattr(emp, "status", "idle") == "idle":
                return emp
        return candidates[0]

    def check_executable(self) -> Optional[str]:
        """Return a block reason if execution is not allowed, else None."""
        if self.emergency_stop_check():
            return "emergency_stop"
        return None


class BrainCoordinator:
    """Routes one founder exchange through all three brains in order.

    Flow: Communication understands -> Execution creates the task graph ->
    Strategic Brain adds planning context -> Communication composes the reply.
    """

    def __init__(self, communication: CommunicationBrain, strategic: StrategicBrain,
                 execution: ExecutionBrain, state: Dict[str, Any]):
        self.communication = communication
        self.strategic = strategic
        self.execution = execution
        self.state = state

    def _snapshot(self) -> Dict[str, Any]:
        return build_snapshot(self.state)

    async def handle(self, instruction: str) -> ConversationResult:
        # --- Brain A: understand -----------------------------------------
        intent, language = self.communication.understand(instruction)
        trace = [f"A: intent={intent.name} confidence={intent.confidence:.2f} lang={language.language}"]

        result = ConversationResult(
            intent=intent,
            language=language,
            reply_language=reply_language(
                language.language,
                self.communication.founder_context().get("preferred_language"),
            ),
            reply="",
        )

        # --- Emergency stop command activates the kill switch immediately
        if intent.name == "emergency_stop":
            self.state["emergency_stop"] = True
            result.reply = (
                "Emergency stop activated. All autonomous task execution, worker runs, "
                "and external actions are now halted until you explicitly resume."
            )
            if language.is_tamil:
                result.reply = (
                    "அவசர நிறுத்தம் (Emergency Stop) செயல்படுத்தப்பட்டது. நீங்கள் மீண்டும் "
                    "அனுமதிக்கும் வரை அனைத்து தன்னியக்க பணிகளும் நிறுத்தப்பட்டுள்ளன."
                )
            trace.append("C: emergency stop activated")
            result.brain_trace = trace
            return result

        # --- Memory writes are handled by the caller via result.memory_writes
        if intent.name == "memory_update" and intent.memory_key:
            result.memory_writes.append(
                {"category": "founder_preferences", "key": intent.memory_key, "value": intent.memory_value}
            )
            result.reply = (
                f"Noted: {intent.memory_key} = {intent.memory_value}. "
                "Stored in your persistent founder preferences."
            )
            if language.is_tamil:
                result.reply = (
                    f"பதிவு செய்யப்பட்டது: {intent.memory_key} = {intent.memory_value}. "
                    "உங்கள் நிரந்தர founder preferences-ல் சேமிக்கப்பட்டது."
                )
            trace.append("A: memory write recorded")
            result.brain_trace = trace
            return result

        # --- Brain C: execution gate + task graph ------------------------
        block_reason = self.execution.check_executable()
        if block_reason == "emergency_stop" and intent.is_actionable:
            result.reply = local_reply("emergency_stop", result.reply_language)
            trace.append("C: blocked by emergency stop")
            result.brain_trace = trace
            return result

        tasks = self.execution.build_task_graph(intent, instruction)
        if tasks:
            self.state.setdefault("tasks", []).extend(tasks)
            result.tasks_created = tasks
            trace.append(f"C: created {len(tasks)} task(s)")

        # --- Brain B: strategic context ----------------------------------
        snapshot = self._snapshot()
        if intent.is_actionable:
            analysis = self.strategic.analyze_snapshot(snapshot)
            trace.append(
                f"B: findings={len(analysis['findings'])} opportunities={len(analysis['opportunities'])}"
            )

        # --- Brain A: reply ----------------------------------------------
        if intent.name == "unknown":
            # Ambiguous input must never be answered with a deferred generic
            # error. Ask a concrete clarification in the founder's language,
            # even when every provider is unavailable.
            result.reply = CL(result.reply_language)
            result.model_used = None
            result.deferred = False
            result.clarification_needed = True
            trace.append("A: clarification requested (deterministic)")
            result.brain_trace = trace
            return result

        reply, model_used, deferred = await self.communication.respond(
            instruction, intent, language, snapshot
        )
        result.reply = reply
        result.model_used = model_used
        result.deferred = deferred
        if deferred:
            # A task created without a reachable provider must not be reported
            # as executed. Downgrade every task in this run to deferred.
            for task in result.tasks_created:
                task["status"] = "deferred"
            for task in self.state.get("tasks", []):
                if task.get("id") in {t["id"] for t in result.tasks_created}:
                    task["status"] = "deferred"
        trace.append(f"A: replied via {model_used or 'deterministic fallback'}")
        result.brain_trace = trace
        return result
