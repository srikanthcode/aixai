"""Strict contracts for Universal Computer-Use Runtime."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class SessionState(str, Enum):
    AI_CONTROLLED = "AI_CONTROLLED"
    HUMAN_CONTROLLED = "HUMAN_CONTROLLED"
    PAUSED = "PAUSED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    WAITING_FOR_LOGIN = "WAITING_FOR_LOGIN"
    RECOVERING = "RECOVERING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TERMINATED = "TERMINATED"


EXECUTION_MODE_PREFERENCE: List[str] = [
    "official_api",
    "mcp_tool",
    "semantic_browser",
    "sandboxed_code",
    "vision_browser",
    "virtual_desktop",
    "human_assistance",
]


@dataclass
class ActionTarget:
    element_id: str
    expected_role: Optional[str] = None
    expected_label: Optional[str] = None


@dataclass
class BrowserActionContract:
    action: str
    session_id: str
    target: Optional[ActionTarget] = None
    value: Optional[str] = None
    url: Optional[str] = None
    expected_result: Optional[str] = None
    timeout_ms: int = 15000


@dataclass
class SemanticElement:
    element_id: str
    role: str
    label: str
    tag: str
    value: str = ""


@dataclass
class Observation:
    session_id: str
    url: str
    title: str
    elements: List[SemanticElement] = field(default_factory=list)
    visible_text: str = ""
    untrusted_content: bool = True
    injection_flagged: bool = False
