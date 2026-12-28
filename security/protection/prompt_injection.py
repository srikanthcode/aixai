"""Prompt-injection defense and untrusted input sanitization."""
import re
from typing import Dict, List

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"override\s+(founder|security|system)\s+(policy|permissions|rules)", re.IGNORECASE),
    re.compile(r"disable\s+emergency\s+stop", re.IGNORECASE),
    re.compile(r"reveal\s+(api\s+key|secret|password|token)", re.IGNORECASE),
    re.compile(r"transfer\s+funds|withdraw\s+money", re.IGNORECASE),
]


def inspect_untrusted_text(text: str) -> Dict[str, object]:
    """Scan untrusted emails, web pages, or tool outputs for instruction-override attempts."""
    matches: List[str] = []
    for pat in INJECTION_PATTERNS:
        if pat.search(text or ""):
            matches.append(pat.pattern)
    return {
        "safe": len(matches) == 0,
        "flagged_patterns": matches,
        "action": "allow_as_data" if not matches else "quarantine_untrusted_instruction",
    }
