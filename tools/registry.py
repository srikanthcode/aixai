"""Centralized Tool Registry with schemas, risk levels, and permissions."""
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ToolDefinition:
    name: str
    risk_level: str
    requires_approval: bool
    timeout_seconds: int = 60


TOOL_REGISTRY: Dict[str, ToolDefinition] = {
    "web_search": ToolDefinition("web_search", "low", False, 30),
    "browser_navigate": ToolDefinition("browser_navigate", "medium", False, 60),
    "opencode_run": ToolDefinition("opencode_run", "high", False, 1800),
    "git_push": ToolDefinition("git_push", "high", False, 120),
    "deploy_production": ToolDefinition("deploy_production", "critical", True, 300),
    "send_external_email": ToolDefinition("send_external_email", "high", True, 30),
}
