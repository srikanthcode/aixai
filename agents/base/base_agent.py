"""Base AI Employee identity, context, permissions, and execution contract."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AgentIdentity:
    employee_id: str
    slug: str
    name: str
    department: str
    role_summary: str
    primary_model: str
    fallback_chain: List[str]
    autonomy_level: int = 2
    daily_spend_limit_inr: float = 0.0


@dataclass
class AgentContext:
    task_id: str
    instruction: str
    company_vision: str = "Architecting the Global Intelligence Era"
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAIEmployee:
    """Base executable AI employee wired to the model gateway and tool registry."""

    def __init__(self, identity: AgentIdentity, tools: Optional[List[str]] = None):
        self.identity = identity
        self.tools = tools or []
        self.status = "idle"
        self.completed_tasks = 0
        self.failed_tasks = 0

    def can_execute_tool(self, tool_name: str, emergency_stop: bool = False) -> bool:
        if emergency_stop:
            return False
        return tool_name in self.tools

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.identity.employee_id,
            "slug": self.identity.slug,
            "name": self.identity.name,
            "department": self.identity.department,
            "primary_model": self.identity.primary_model,
            "fallback_chain": self.identity.fallback_chain,
            "autonomy_level": self.identity.autonomy_level,
            "tools": self.tools,
            "status": self.status,
        }
