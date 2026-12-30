"""Founder language intelligence: Tamil, English, and Tamil-English mixed detection.

The AI CEO must understand the founder when he speaks Tamil, English, or a
mix of both (Tanglish), and reply in the same style. Detection is
deterministic Unicode/script analysis so it works offline and costs no
model tokens.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

# Tamil script Unicode block: U+0B80..U+0BFF
_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
# Latin words of at least 2 letters (ignores single letters, digits, symbols)
_LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")

LANG_EN = "en"
LANG_TA = "ta"
LANG_MIXED = "ta-en"


@dataclass(frozen=True)
class LanguageAnalysis:
    language: str  # "en" | "ta" | "ta-en"
    tamil_chars: int
    latin_words: int
    confidence: float

    @property
    def is_tamil(self) -> bool:
        return self.language in (LANG_TA, LANG_MIXED)

    @property
    def is_english(self) -> bool:
        return self.language in (LANG_EN, LANG_MIXED)


def detect_language(text: str) -> LanguageAnalysis:
    """Detect whether the founder wrote in English, Tamil, or a mix.

    Rules:
    - No Tamil characters -> English.
    - Tamil characters but no Latin words -> Tamil.
    - Both present -> mixed (ta-en).
    - Empty/whitespace -> English with zero confidence.
    """
    if not text or not text.strip():
        return LanguageAnalysis(LANG_EN, 0, 0, 0.0)

    tamil_chars = len(_TAMIL_RE.findall(text))
    latin_words = len(_LATIN_WORD_RE.findall(text))

    if tamil_chars == 0:
        return LanguageAnalysis(LANG_EN, 0, latin_words, 1.0 if latin_words else 0.5)
    if latin_words == 0:
        return LanguageAnalysis(LANG_TA, tamil_chars, 0, 1.0)

    # Both scripts present: mostly Latin words with a few Tamil characters
    # (e.g. "ஹாய்" transliteration noise) still counts as mixed — but if Tamil
    # is negligible (< 3 chars) treat as English with a Tamil touch.
    if tamil_chars < 3:
        return LanguageAnalysis(LANG_EN, tamil_chars, latin_words, 0.7)
    return LanguageAnalysis(LANG_MIXED, tamil_chars, latin_words, 0.9)


# ---------------------------------------------------------------------------
# Reply templates in the founder's language.
# The CEO must never fabricate results; when models are unavailable the
# honest fallback message is returned in the founder's own language.
# ---------------------------------------------------------------------------

TEMPLATES = {
    "model_unavailable": {
        LANG_EN: (
            "All model endpoints are currently unavailable, so I cannot generate "
            "a strategic response right now. Your instruction has been recorded "
            "and will be executed when a provider recovers."
        ),
        LANG_TA: (
            "தற்போது அனைத்து model endpoint-களும் கிடைக்கவில்லை, அதனால் "
            "strategic response உருவாக்க முடியவில்லை. உங்கள் உத்தரவு பதிவு "
            "செய்யப்பட்டுள்ளது; provider மீண்டும் கிடைத்ததும் செயல்படுத்தப்படும்."
        ),
        LANG_MIXED: (
            "இப்போது அனைத்து model endpoints-யும் available இல்லை, அதனால் "
            "strategic response generate பண்ண முடியல. உங்கள் instruction "
            "record பண்ணிட்டேன்; provider recover ஆனதும் execute பண்றேன்."
        ),
    },
    "emergency_stop": {
        LANG_EN: (
            "Emergency stop is active. No new tasks will be created until you "
            "disable it from the dashboard."
        ),
        LANG_TA: (
            "Emergency stop செயல்படுத்தப்பட்டுள்ளது. நீங்கள் dashboard-ல் "
            "மீண்டும் enable செய்யும் வரை புதிய tasks எதுவும் உருவாக்கப்படாது."
        ),
        LANG_MIXED: (
            "Emergency stop active-ஆ இருக்கு. நீங்கள் dashboard-ல் "
            "disable பண்ணும் வரை புதிய tasks எதுவும் create ஆகாது."
        ),
    },
    "greeting": {
        LANG_EN: "Hello Srikanth. I am online and monitoring the company. What would you like to work on?",
        LANG_TA: "வணக்கம் ஸ்ரீகாந்த். நான் ஆன்லைனில் இருக்கிறேன், நிறுவனத்தை கண்காணித்து வருகிறேன். என்ன வேலை செய்ய விரும்புகிறீர்கள்?",
        LANG_MIXED: "வணக்கம் Srikanth. நான் online-ல் இருக்கேன், company-ஐ monitor பண்ணிட்டு இருக்கேன். என்ன work பண்ணணும்?",
    },
}


def local_reply(kind: str, language: str) -> str:
    """Return a deterministic, honest reply in the founder's language."""
    table = TEMPLATES.get(kind, TEMPLATES["model_unavailable"])
    if language not in table:
        language = LANG_EN
    return table[language]


CLARIFICATIONS = {
    LANG_EN: (
        "I need one clarification before I create work: what should I focus on "
        "first, and what does a good result look like?"
    ),
    LANG_TA: (
        "ஒரு தெளிவான கேள்வி: முதலில் எதை நோக்கி வேலை செய்வது, "
        "நல்ல விளைவு எப்படி இருக்க வேண்டும்?"
    ),
    LANG_MIXED: (
        "ஒரு தெளிவான கேள்வி: முதலில் எதை focus பண்ணு, "
        "good result எப்படி இருக்க வேண்டும்?"
    ),
}


def clarification_question(language: str) -> str:
    """Ask a concrete clarification for ambiguous input (never a model guess)."""
    return CLARIFICATIONS.get(language, CLARIFICATIONS[LANG_EN])


CL = clarification_question


def reply_language(detected: str, preferred: Optional[str] = None) -> str:
    """Choose reply language: founder's stored preference wins if it is valid,
    otherwise match what the founder just used."""
    if preferred in (LANG_EN, LANG_TA, LANG_MIXED):
        return preferred
    return detected if detected in (LANG_EN, LANG_TA, LANG_MIXED) else LANG_EN
