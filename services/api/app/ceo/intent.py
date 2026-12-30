"""Founder intent detection for natural (non-command) instructions.

The founder speaks in Tamil, English, or mixed language and must not need
rigid command syntax. This module converts a natural instruction into a
structured intent so the Execution Brain can build a task graph.

Deterministic keyword/regex scoring — no model tokens required.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

# Intent taxonomy mapped to execution behaviour.
INTENT_STATUS_REPORT = "status_report"        # answer-only, no tasks
INTENT_RESEARCH = "research"                  # research + product discovery
INTENT_BUILD = "build_product"                # product factory pipeline
INTENT_REVENUE = "revenue_report"             # finance reporting
INTENT_DEPLOY = "deploy"                      # deployment pipeline
INTENT_CUSTOMER_ACQUISITION = "customer_acquisition"
INTENT_MARKETING = "marketing"
INTENT_EMERGENCY_STOP = "emergency_stop"
INTENT_MEMORY = "memory_update"               # store/correct a preference
INTENT_PLAN = "plan"                        # internal planning, no external side effects
INTENT_UNKNOWN = "unknown"

# Multilingual keyword tables (English + Tamil + Tanglish transliterations).
_KEYWORDS: dict[str, List[str]] = {
    INTENT_RESEARCH: [
        "research", "find out", "discover", "trending", "market trend",
        "opportunit", "competitor", "what's new", "analyze market",
        "ஆராய", "ஆய்வு", "தேடி", "ட்ரெண்ட்", "வாய்ப்பு",
        "research பண்ணு", "தேடு",
    ],
    INTENT_BUILD: [
        "build", "create", "develop", "ship", "make an app", "make a product",
        "new product", "prototype", "generate the application",
        "உருவாக்கு", "உருவாக்கணும்", "பில்டு", "செய்யு",
        "build பண்ணு", "app உருவாக்கு",
    ],
    INTENT_PLAN: [
        "plan", "prepare a plan", "draft a plan", "outline a plan", "execution plan",
        "à®¨à®¿à®²à¯ˆà®®à¯ˆ à®šà¯†à®¯à¯à®¯à¯",
    ],
    INTENT_DEPLOY: [
        "deploy", "publish", "release", "push to production", "preview link",
        "டிப்லாய்", "வெளியிடு",
        "deploy பண்ணு", "preview அனுப்பு",
    ],
    INTENT_REVENUE: [
        "revenue", "profit", "income", "earnings", "payments", "how much did we make",
        "financial", "balance", "முதலீடு", "வருமானம்", "லாபம்",
        "revenue எவ்வளவு", "பணம் எவ்வளவு",
    ],
    INTENT_CUSTOMER_ACQUISITION: [
        "customer", "lead", "client", "outreach", "sales pipeline", "prospect",
        "acquire", "புது வாடிக்கையாளர்", "வாடிக்கையாளர்",
        "customer தேடு", "lead எடு",
    ],
    INTENT_MARKETING: [
        "marketing", "campaign", "seo", "social media", "advertise", "promotion",
        "content calendar", "மார்க்கெட்டிங்", "விளம்பரம்",
        "campaign போடு",
    ],
    INTENT_STATUS_REPORT: [
        "how is", "how's", "status", "growth", "report", "summary",
        "what happened", "நிலைமை", "எப்படி இருக்கு", "வளர்ச்சி",
        "என்ன நடந்தது", "சொல்லு",
    ],
    INTENT_EMERGENCY_STOP: [
        "stop everything", "emergency stop", "halt all", "stop all tasks",
        "நிறுத்து", "நிறுத்தணும்", "ஸ்டாப்",
    ],
    INTENT_MEMORY: [
        "remember that", "from now on", "note that", "save this preference",
        "update my preference", "மறந்துடாதே", "நினைவில் வை",
        "remember பண்ணு",
    ],
}

# Specific memory keys the founder may set with "remember that X is Y".
_MEMORY_KEY_PATTERNS = [
    (re.compile(r"budget(?:\s*limit)?\s*(?:is|:)\s*(.+)", re.I), "budget_limit"),
    (re.compile(r"preferred\s*language\s*(?:is|:)\s*(.+)", re.I), "preferred_language"),
    (re.compile(r"response\s*(?:style|detail)\s*(?:is|:)\s*(.+)", re.I), "response_style"),
    (re.compile(r"report(?:ing)?\s*frequency\s*(?:is|:)\s*(.+)", re.I), "reporting_frequency"),
    (re.compile(r"risk\s*tolerance\s*(?:is|:)\s*(.+)", re.I), "risk_tolerance"),
]

# Priority: higher wins when several intents score equally.
_PRIORITY = {
    INTENT_EMERGENCY_STOP: 100,
    INTENT_MEMORY: 90,
    INTENT_REVENUE: 60,
    INTENT_BUILD: 55,
    INTENT_PLAN: 53,
    INTENT_DEPLOY: 54,
    INTENT_CUSTOMER_ACQUISITION: 50,
    INTENT_MARKETING: 45,
    INTENT_RESEARCH: 40,
    INTENT_STATUS_REPORT: 30,
}


@dataclass(frozen=True)
class Intent:
    name: str
    confidence: float
    matched_keywords: List[str] = field(default_factory=list)
    memory_key: Optional[str] = None
    memory_value: Optional[str] = None

    @property
    def is_actionable(self) -> bool:
        """True when the intent should create executable tasks."""
        return self.name not in (INTENT_UNKNOWN, INTENT_STATUS_REPORT, INTENT_MEMORY)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def detect_intent(instruction: str) -> Intent:
    """Score the instruction against all keyword tables and return the best.

    Ambiguous instructions return INTENT_UNKNOWN so the CEO asks for
    clarification instead of guessing (spec Section 5).
    """
    text = _normalize(instruction)
    if not text:
        return Intent(INTENT_UNKNOWN, 0.0)

    scores: dict[str, List[str]] = {}
    for intent, keywords in _KEYWORDS.items():
        hits = [kw for kw in keywords if kw.lower() in text]
        if hits:
            scores[intent] = hits

    if not scores:
        return Intent(INTENT_UNKNOWN, 0.1)

    # Most keyword hits wins (the dominant request), priority breaks ties
    # so emergency stop and memory writes always outrank incidental matches.
    best = max(
        scores,
        key=lambda name: (len(scores[name]), _PRIORITY.get(name, 0)),
    )
    hits = scores[best]
    # Confidence: more distinct hits -> more confident, capped at 0.95.
    confidence = min(0.5 + 0.15 * len(hits), 0.95)

    memory_key = memory_value = None
    if best == INTENT_MEMORY:
        memory_key, memory_value = _extract_memory(instruction)

    return Intent(best, confidence, matched_keywords=hits, memory_key=memory_key, memory_value=memory_value)


def _extract_memory(instruction: str) -> tuple[Optional[str], Optional[str]]:
    for pattern, key in _MEMORY_KEY_PATTERNS:
        match = pattern.search(instruction)
        if match:
            return key, match.group(1).strip().rstrip(".")
    return None, None
