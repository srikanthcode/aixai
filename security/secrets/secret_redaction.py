"""Redact API keys, tokens, and credentials from logs and AI prompts."""
import re

SECRET_PATTERNS = [
    re.compile(r"\b(sk-[A-Za-z0-9_-]{12,})\b"),
    re.compile(r"\b(st_[A-Za-z0-9_-]{12,})\b"),
    re.compile(r"\b(fai_[A-Za-z0-9_-]{12,})\b"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9._-]{12,}", re.IGNORECASE),
    re.compile(r"(rzp_(?:live|test)_[A-Za-z0-9]{8,})"),
    re.compile(r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{8,})\b"),
    re.compile(r"\b(github_pat_[A-Za-z0-9_]{12,})\b"),
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"(?i)\b((?:api[_-]?key|token|secret|password|passwd|authorization)\s*[=:]\s*)[^\s,;\"']{4,}"),
]


def redact_secrets(text: str) -> str:
    """Replace sensitive credentials with [REDACTED] before logging or prompt assembly."""
    masked = text or ""
    for pat in SECRET_PATTERNS:
        if pat.groups >= 1 and "Bearer" in pat.pattern:
            masked = pat.sub(r"\1[REDACTED]", masked)
        else:
            masked = pat.sub("[REDACTED]", masked)
    return masked
