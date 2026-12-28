"""Deterministic security broker for computer-use origins, paths, and permissions."""
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from security.protection.prompt_injection import inspect_untrusted_text

BLOCKED_HOSTS = {"169.254.169.254", "0.0.0.0"}
CONSEQUENTIAL_ACTIONS = {"browser.submit_payment", "browser.delete_account", "terminal.privileged", "deploy.production"}


class ComputerUsePermissionBroker:
    def __init__(self, allowed_origins: Optional[List[str]] = None, allow_localhost_test: bool = False):
        self.allowed_origins = allowed_origins or []
        self.allow_localhost_test = allow_localhost_test

    def check_origin(self, url: str) -> Dict[str, Any]:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return {"allowed": False, "reason": "invalid_scheme"}
        host = (parsed.hostname or "").lower()
        if not host or host in BLOCKED_HOSTS:
            return {"allowed": False, "reason": "blocked_host"}
        if host in {"localhost", "127.0.0.1"} and not self.allow_localhost_test:
            return {"allowed": False, "reason": "localhost_blocked"}
        if self.allowed_origins:
            origin = f"{parsed.scheme}://{parsed.netloc}"
            if origin not in self.allowed_origins and host not in self.allowed_origins:
                return {"allowed": False, "reason": "origin_not_in_allowlist"}
        return {"allowed": True}

    def check_path(self, workspace_root: Path, requested_path: Path) -> Dict[str, Any]:
        try:
            resolved_root = workspace_root.resolve()
            resolved_target = requested_path.resolve()
            resolved_target.relative_to(resolved_root)
            return {"allowed": True, "path": str(resolved_target)}
        except Exception:
            return {"allowed": False, "reason": "path_outside_workspace"}

    def authorize_action(self, action_name: str, emergency_stop: bool, approved: bool = False) -> Dict[str, Any]:
        if emergency_stop:
            return {"allowed": False, "requires_approval": False, "reason": "emergency_stop_active"}
        if action_name in CONSEQUENTIAL_ACTIONS and not approved:
            return {"allowed": False, "requires_approval": True, "reason": "founder_approval_required"}
        return {"allowed": True, "requires_approval": False}

    def scan_observation(self, text: str) -> Dict[str, Any]:
        return inspect_untrusted_text(text)
