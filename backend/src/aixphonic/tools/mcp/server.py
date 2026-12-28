"""MCP-compatible Tool Server with zero-trust policy & emergency-stop enforcement."""
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List
from security.secrets.secret_redaction import redact_secrets


@dataclass
class MCPToolSpec:
    name: str
    description: str
    risk_level: str  # low | medium | high | critical
    requires_approval: bool
    input_schema: Dict[str, Any]
    timeout_seconds: int = 60
    idempotent: bool = True
    handler: Callable[[Dict[str, Any]], Dict[str, Any]] | None = None


class MCPToolServer:
    """Centralized MCP tool executor enforcing permissions, redaction, and emergency stop."""

    def __init__(self, emergency_stop_fn: Callable[[], bool], audit_fn: Callable[..., None] | None = None):
        self.emergency_stop_fn = emergency_stop_fn
        self.audit_fn = audit_fn
        self.tools: Dict[str, MCPToolSpec] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        defaults = [
            MCPToolSpec("company_database_query", "Read verified company metrics", "low", False, {"type": "object"}),
            MCPToolSpec("browser_navigate", "Fetch public URL as untrusted data", "medium", False, {"type": "object", "required": ["url"]}),
            MCPToolSpec("opencode_execute", "Run OpenCode on authorized InstaBox VM", "high", False, {"type": "object", "required": ["prompt"]}, timeout_seconds=1800, idempotent=False),
            MCPToolSpec("github_create_pr", "Open pull request in authorized repository", "high", False, {"type": "object", "required": ["repo", "branch"]}),
            MCPToolSpec("deploy_production", "Deploy approved build to Vercel/Render", "critical", True, {"type": "object", "required": ["project"]}),
            MCPToolSpec("send_external_email", "Send authorized email via Gmail OAuth", "high", True, {"type": "object", "required": ["to", "subject"]}, idempotent=False),
            MCPToolSpec("razorpay_payment_status", "Verify Razorpay payment state", "low", False, {"type": "object", "required": ["payment_id"]}),
        ]
        for t in defaults:
            self.tools[t.name] = t

    def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "risk_level": t.risk_level,
                "requires_approval": t.requires_approval,
                "timeout_seconds": t.timeout_seconds,
                "idempotent": t.idempotent,
                "input_schema": t.input_schema,
            }
            for t in self.tools.values()
        ]

    def execute(self, actor: str, tool_name: str, arguments: Dict[str, Any], approved: bool = False) -> Dict[str, Any]:
        if self.emergency_stop_fn():
            self._audit(actor, f"mcp:{tool_name}", "blocked", "emergency_stop_active")
            return {"ok": False, "blocked": True, "reason": "emergency_stop_active"}

        spec = self.tools.get(tool_name)
        if not spec:
            self._audit(actor, f"mcp:{tool_name}", "error", "unknown_tool")
            return {"ok": False, "error": f"Unknown tool: {tool_name}"}

        if spec.requires_approval and not approved:
            self._audit(actor, f"mcp:{tool_name}", "blocked", "founder_approval_required")
            return {"ok": False, "blocked": True, "reason": "founder_approval_required"}

        redacted_args = redact_secrets(str(arguments))
        self._audit(actor, f"mcp:{tool_name}", "executed", redacted_args)
        if spec.handler:
            return {"ok": True, "result": spec.handler(arguments)}
        return {"ok": True, "tool": tool_name, "status": "ready_for_adapter"}

    def _audit(self, actor: str, resource: str, outcome: str, detail: str) -> None:
        if self.audit_fn:
            self.audit_fn(actor=actor, action="tool_call", resource=resource, outcome=outcome, detail=detail)
