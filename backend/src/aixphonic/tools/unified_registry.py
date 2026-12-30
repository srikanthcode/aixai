"""Unified tool registry with schema validation, permissions, risk and audit."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ToolSpec:
    name: str
    category: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    required_permissions: tuple[str, ...] = ()
    risk: str = "low"
    resource_scope: str = "local"
    timeout_seconds: int = 30
    verification_rules: tuple[str, ...] = ()
    handler: Optional[Callable[[Dict[str, Any]], Any]] = None
    audit_policy: str = "always"
    retry_policy: Optional[Dict[str, Any]] = None


class UnifiedToolRegistry:
    def __init__(self, enforcer: Any = None, audit_fn: Optional[Callable[..., None]] = None, credential_provider: Any = None):
        self.enforcer = enforcer
        self.audit_fn = audit_fn
        self.credential_provider = credential_provider
        self.tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def list(self) -> List[Dict[str, Any]]:
        return [{"name": t.name, "category": t.category, "description": t.description, "risk": t.risk, "required_permissions": list(t.required_permissions)} for t in self.tools.values()]

    def list_tools(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        items = self.list()
        if category:
            items = [i for i in items if i.get("category") == category]
        return items

    def _validate(self, schema: Dict[str, Any], args: Dict[str, Any]) -> Optional[str]:
        if schema.get("type") == "object":
            for req in schema.get("required", []):
                if req not in args:
                    return f"missing_required_argument:{req}"
            props = schema.get("properties", {})
            for k, v in args.items():
                if k in props:
                    expected = props[k].get("type")
                    if expected == "string" and not isinstance(v, str):
                        return f"invalid_type:{k}:string"
                    if expected == "integer" and not isinstance(v, int):
                        return f"invalid_type:{k}:integer"
                    if expected == "boolean" and not isinstance(v, bool):
                        return f"invalid_type:{k}:boolean"
                    if expected == "object" and not isinstance(v, dict):
                        return f"invalid_type:{k}:object"
        return None

    async def execute(self, actor: str, tool_name: str, arguments: Dict[str, Any], *, permissions: tuple[str, ...] = (), approved: bool = False, url: str | None = None, workspace: str | None = None, **kwargs: Any) -> Dict[str, Any]:
        spec = self.tools.get(tool_name)
        if not spec:
            return {"ok": False, "error": "unknown_tool"}
        missing = [p for p in spec.required_permissions if p not in permissions]
        if missing:
            return {"ok": False, "reason": f"missing_permissions:{','.join(missing)}"}
        if self.enforcer is not None:
            gate = self.enforcer.check(tool_name, risk=spec.risk, actor=actor, approved=approved, url=url, workspace=workspace)
            if not gate.get("allowed"):
                return {"ok": False, **gate}
        err = self._validate(spec.input_schema, arguments or {})
        if err:
            return {"ok": False, "error": err}
        if spec.handler is None:
            return {"ok": False, "error": "no_handler"}
        result = spec.handler(arguments or {})
        verified = True
        for rule in spec.verification_rules:
            if rule == "non_empty":
                verified = verified and bool(result)
        if self.audit_fn:
            self.audit_fn(actor=actor, tool=tool_name, ok=True)
        return {"ok": True, "result": result, "verified": verified}
