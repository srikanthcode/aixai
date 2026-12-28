"""Aixphonic AI CEO — three-brain executive intelligence package."""
from .brains import (
    BrainCoordinator,
    CommunicationBrain,
    ExecutionBrain,
    StrategicBrain,
)
from .intent import Intent, detect_intent
from .language import LanguageAnalysis, detect_language

__all__ = [
    "BrainCoordinator",
    "CommunicationBrain",
    "ExecutionBrain",
    "StrategicBrain",
    "Intent",
    "detect_intent",
    "LanguageAnalysis",
    "detect_language",
]
