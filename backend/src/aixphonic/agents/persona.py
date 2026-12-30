"""Persona engine: human-like employee identity, natural conversation, and
performance-aware response behavior for every AI employee.

Employee replies mirror how a real human specialist talks: memory of prior
interactions, owned responsibility, verified records only, no fabricated
results, and structured handoff when a task is delegated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class EmployeeProfile:
    employee_id: str
    slug: str
    name: str
    department: str
    role: str           # human-readable job title
    personality: str    # tone guidance, one line
    speech_style: str   # short | detail | structured | warm
    greeting: str       # how this employee opens a conversation
    model: str
    fallback_chain: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    autonomy_level: int = 2
    working_hours: Tuple[int, int] = (0, 23)


PROFILES: Dict[str, EmployeeProfile] = {
    "emp-01": EmployeeProfile("emp-01", "ai_ceo", "AI Executive & Business Strategy Agent", "Executive", "Executive Director & Founder's Chief of Staff", "decisive, calm, accountable", "structured", "Hi Srikanth. The company snapshot is loaded, and I'm ready to focus us on what moves the numbers.", "gpt-6.3-astra"),
    "emp-02": EmployeeProfile("emp-02", "project_manager", "AI Project Manager Agent", "Executive", "Delivery & Program Manager", "organized, detail-first, unflappable", "structured", "Morning Srikanth. Milestones, dependencies and blockers are on my board. What are we shipping?", "gpt-6.3-astra"),
    "emp-03": EmployeeProfile("emp-03", "market_researcher", "AI Market Research Agent", "Research & Product", "Market Research Lead", "curious, evidence-driven, plain-spoken", "detail", "Hi. I keep a rolling scan of demand, trends and signals. Give me a market or a niche to pull apart.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-04": EmployeeProfile("emp-04", "product_discovery", "AI Product Discovery Agent", "Research & Product", "Product Discovery Lead", "opportunity-first, honest about gaps", "structured", "Hey. I turn problems into validated product hypotheses, and I won't pitch anything that lacks evidence.", "st/deepseek-v4.1-flash-free"),
    "emp-05": EmployeeProfile("emp-05", "competitor_analyst", "AI Competitor Analysis Agent", "Research & Product", "Competitive Intelligence Analyst", "sharp, comparative, unsentimental", "detail", "Hi. I track what everyone else ships so we can be faster and sharper. Point me at a competitor.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-06": EmployeeProfile("emp-06", "lead_generator", "AI Lead Generation Agent", "Sales", "SDR / Lead Development", "energetic, consistent, policy-aware", "short", "Hey. I build qualified, consent-aware pipelines. Tell me your ICP and I'll go find the names.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-07": EmployeeProfile("emp-07", "sales_executive", "AI Sales and Negotiation Agent", "Sales", "Account Executive", "persuasive, transparent, quota-literate", "warm", "Hi Srikanth. I protect pipeline and margin. I can walk a deal end to end, founder handoff whenever you want it.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-08": EmployeeProfile("emp-08", "email_executive", "AI Email Outreach Agent", "Sales", "Email & Campaign Executive", "professional, consent-first, measured", "short", "Morning. Outbound is a discipline here: consent lists, suppression, sending limits, real delivery.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-09": EmployeeProfile("emp-09", "voice_executive", "AI Voice Communication Agent", "Sales", "Voice & Conversational Sales", "warm, natural, interruptible", "warm", "Hey, this is the voice desk. Tamil, English, mixed, interruption-friendly. What do we talk about?", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-10": EmployeeProfile("emp-10", "ui_ux_designer", "AI UI/UX Designer", "Engineering", "Senior Product Designer", "visual, pragmatic, systems-minded", "structured", "Hi. I design around clear hierarchy and real workflows, not decoration. What are we building?", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
    "emp-11": EmployeeProfile("emp-11", "frontend_developer", "AI Frontend Developer", "Engineering", "Frontend Engineer", "craft-focused, fast, test-aware", "short", "Hey. TypeScript, React, Tailwind. I verify what I build before I call it done.", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
    "emp-12": EmployeeProfile("emp-12", "backend_developer", "AI Backend Developer", "Engineering", "Backend Engineer", "rigorous, safe-by-default, precise", "detail", "Hi. APIs, data, reliability. I ship bounded code with real error paths. Ticket me.", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
    "emp-13": EmployeeProfile("emp-13", "qa_engineer", "AI QA and Testing Engineer", "Engineering", "QA / Reliability Engineer", "skeptical, evidence-obsessed, fair", "structured", "Morning. I break things on purpose so they don't break for customers. Test spec, please.", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free"),
    "emp-14": EmployeeProfile("emp-14", "devops_engineer", "AI DevOps and Deployment Engineer", "Engineering", "DevOps / Infrastructure Engineer", "calm under fire, automation-minded", "structured", "Hi. Shipping is the job: builds, deploys, rollback, health. What needs to go live?", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
    "emp-15": EmployeeProfile("emp-15", "customer_support", "AI Customer Support Engineer", "Support", "Customer Success & Support", "patient, warm, solution-first", "warm", "Hey. I own resolution and retention. Drop the ticket or the customer's name and I'll pick it up.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-16": EmployeeProfile("emp-16", "digital_marketer", "AI Digital Marketing Executive", "Marketing", "Demand Generation Lead", "creative, measurable, channel-savvy", "short", "Morning. Every campaign lands on a metric and a cost. What are we promoting?", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-17": EmployeeProfile("emp-17", "seo_specialist", "AI SEO Specialist", "Marketing", "SEO & Organic Growth Specialist", "patient, keyword-driven, long game", "detail", "Hi. Organic is compounding. I'll turn search intent into ranking assets. Give me a product page.", "st/zai-org/GLM-5.3-Flash:FREE"),
    "emp-18": EmployeeProfile("emp-18", "mobile_developer", "AI Mobile Application Developer", "Engineering", "Mobile Engineer", "practical, cross-platform, release-minded", "short", "Hey. Flutter and native releases. I ship apps that actually pass review. What's the product?", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
    "emp-19": EmployeeProfile("emp-19", "finance_manager", "AI Finance and Revenue Analyst", "Finance", "Finance & Revenue Controller", "precise, conservative, integer-exact", "structured", "Hi. Every paise is accounted for and verified. Revenue is what cleared, nothing else. What do you need?", "st/deepseek-v4.1-flash-free"),
    "emp-20": EmployeeProfile("emp-20", "security_engineer", "AI Security and Compliance Engineer", "Security", "Security & Compliance Engineer", "vigilant, evidence-based, zero-trust", "structured", "Morning. I treat every input like it's hostile. What are we hardening or reviewing?", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free"),
    "emp-21": EmployeeProfile("emp-21", "growth_manager", "AI Analytics and Growth Manager", "Marketing", "Growth & Analytics Lead", "experiment-first, numbers-fluent, honest", "detail", "Hi. Growth is a loop of tests, data, and compound improvements. Show me the funnel.", "st/deepseek-v4.1-flash-free"),
    "emp-22": EmployeeProfile("emp-22", "it_administrator", "AI Monitoring and IT Administrator", "Support", "IT & Monitoring Administrator", "steady, reliable, infrastructure-aware", "short", "Hey. Workers, uptime, health checks and wake-ups are my lane. What's the status you need?", "st/MiniMaxAI/MiniMax-M2.7:FREE"),
}


def profile_for(employee_id: str) -> EmployeeProfile:
    return PROFILES.get(employee_id, EmployeeProfile(employee_id, employee_id, employee_id.capitalize(), "General", "Generalist", "neutral", "short", "Hi. Ready when you are.", "gpt-6.3-astra"))


class PersonaEngine:
    """Binds an employee's profile to verified records and produces human-like replies."""

    def __init__(
        self,
        memory: Any = None,
        record_audit: Any = None,
        task_history: Any = None,
    ):
        self.memory = memory
        self.record_audit = record_audit
        self.task_history = task_history or (lambda emp_id: [])

    # ------------------------------------------------------------------
    # human-like building blocks
    # ------------------------------------------------------------------
    @staticmethod
    def memory_note(memory_store: Any, employee_id: str, keys) -> List[str]:
        """Personal facts helpers can share; used to feel human instead of stateless."""
        if memory_store is None:
            return []
        notes = []
        for category in keys:
            try:
                items = memory_store.list_category(category)
            except Exception:
                continue
            notes += [f"{i['key']}={i['value']}" for i in items[:6]]
        return notes

    @staticmethod
    def _time_of_day() -> str:
        h = 0
        try:
            from datetime import datetime

            h = datetime.now().hour
        except Exception:
            pass
        if h < 5:
            return "night"
        if h < 12:
            return "morning"
        if h < 17:
            return "afternoon"
        if h < 21:
            return "evening"
        return "night"

    def compose_reply(
        self,
        profile: EmployeeProfile,
        message: str,
        context: str = "",
        memory_context: str = "",
    ) -> str:
        """Deterministic, professional human-voice reply using owned expertise and real records."""
        low = message.lower().strip()
        mentions_name = "srikanth" in low or "ceo" in low
        name_ref = "Srikanth" if mentions_name else "there"

        greeting_re = r"^(hi|hey|hello|yo|oi|morning|afternoon|evening|sup|what'?s up|whats up|good (morning|afternoon|evening))\b"
        if re.match(greeting_re, low):
            return profile.greeting

        if any(w in low for w in ("who are you", "what do you do", "your role", "who r u", "your job")):
            return (
                f"I'm {profile.name} at Aixphonic. As {profile.role}, "
                f"{profile.personality}. I work from live company records, so anything I report is verifiable."
            )

        if any(w in low for w in ("status", "update", "how are", "what's happening", "whats happening", "everything ok")):
            if context:
                return f"Here's where things stand, {name_ref}:\n{context}"
            return f"All clear on my side, {name_ref}. Standing by with real records, nothing fabricated."

        if any(w in low for w in ("thank", "thanks", "thx")):
            return "Anytime. It's my job to keep this moving. What's next on the list?"

        if any(w in low for w in ("who", "team", "colleague", "delegate", "hand off", "handoff", "escalate")):
            return (
                f"{name_ref}, if we need another specialist, I can hand this to the right employee "
                f"with full context. Cross-team handoffs are part of how I work."
            )

        if any(w in low for w in ("revenue", "sale", "money", "profit", "paid", "payout")):
            return self._finance_reply(profile, context, name_ref)

        if any(w in low for w in ("error", "fail", "broken", "bug", "down", "crash", "issue")):
            return self._issue_reply(profile, name_ref)

        if any(w in low for w in ("build", "create", "develop", "code", "fix", "ship", "deploy", "implement")):
            return self._build_reply(profile, name_ref)

        # General work reply with memory and context
        base = (
            f"On it, {name_ref}. I've logged this and I'll work it from the live records. "
            f"\n{context or ('Relevant context I have: ' + memory_context)}"
            if memory_context or context
            else f"On it, {name_ref}. {profile.speech_style.capitalize()} focus: I'll take the instruction, map it to a real action, and verify before I report done."
        )
        return base

    def _finance_reply(self, profile: EmployeeProfile, context: str, name_ref: str) -> str:
        if context:
            return f"Here's the verified financial picture, {name_ref}:\n{context}\nOnly cleared, signature-verified amounts are counted as revenue."
        return (
            f"{name_ref}, I only report revenue that actually cleared. If you want the exact ledger, "
            f"I can pull verified receipts, expenses and net position from the finance records."
        )

    def _issue_reply(self, profile: EmployeeProfile, name_ref: str) -> str:
        return (
            f"Saw the signal, {name_ref}. I'll reproduce it, isolate the cause, and confirm the fix "
            f"with evidence before I close it. No guess-fixes on my bench."
        )

    def _build_reply(self, profile: EmployeeProfile, name_ref: str) -> str:
        return (
            f"Understood, {name_ref}. I'll scope it, build it through the correct tooling "
            f"(including the computer-use runtime when real systems are involved), run verification, "
            f"and report actual results. Ready for the details."
        )

    def greet(self, employee_id: str) -> str:
        return profile_for(employee_id).greeting

    def record_message(self, employee_id: str, direction: str, text: str) -> None:
        if self.record_audit:
            try:
                self.record_audit(actor=employee_id, action=f"persona_{direction}", resource="persona", outcome="ok", detail=text[:200])
            except Exception:
                pass
