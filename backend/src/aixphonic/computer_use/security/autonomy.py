"""Founder-configurable autonomy levels with hard, non-escalatable restrictions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urlparse

LEVELS = ("ask", "edits", "auto", "full_workspace")

HARD_BANNED_ACTIONS = frozenset({
    "host.format", "host.shutdown", "host.reboot", "security.policy.modify",
    "security.approval.disable", "security.emergency_stop.disable",
    "credentials.read", "credentials.export", "credentials.disclose",
    "finance.transfer", "finance.payment", "finance.refund",
    "production.deploy.unapproved", "data.exfiltrate", "worker.revoke.self",
})
RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


@dataclass(frozen=True)
class AutonomyPolicy:
    level: str = "ask"
    allowed_workspaces: tuple[str, ...] = ()
    allowed_origins: tuple[str, ...] = ()
    allowed_binaries: tuple[str, ...] = ("python", "pytest", "git", "node", "ls", "dir")
    preauthorized_tools: frozenset[str] = frozenset()
    max_steps: int = 20

    def __post_init__(self) -> None:
        if self.level not in LEVELS:
            raise ValueError(f"unknown_autonomy_level:{self.level}")


def origin_allowed(url: str, allowed_origins: Iterable[str]) -> bool:
    parsed = urlparse(url or "")
    if parsed.scheme not in {"http", "https"}:
        return False
    host = (parsed.hostname or "").lower()
    if not host or host in {"169.254.169.254", "0.0.0.0", "metadata.google.internal"}:
        return False
    origins = list(allowed_origins)
    if not origins:
        return True
    return f"{parsed.scheme}://{parsed.netloc}" in origins or host in origins


class AutonomyEnforcer:
    """Deterministic gate: emergency stop, hard bans, level, risk, scope."""

    def __init__(self, policy: AutonomyPolicy | None = None, emergency_stop_fn=None):
        self.policy = policy or AutonomyPolicy()
        self.emergency_stop_fn = emergency_stop_fn or (lambda: False)

    def check(
        self,
        action: str,
        *,
        risk: str = "low",
        actor: str = "employee",
        approved: bool = False,
        url: str | None = None,
        workspace: str | None = None,
    ) -> dict:
        if self.emergency_stop_fn():
            return {"allowed": False, "blocked": True, "reason": "emergency_stop_active"}
        if action in HARD_BANNED_ACTIONS:
            return {"allowed": False, "blocked": True, "reason": "hard_banned_action"}
        if actor == "model" and action.startswith("autonomy."):
            return {"allowed": False, "blocked": True, "reason": "self_escalation_blocked"}
        if url and not origin_allowed(url, self.policy.allowed_origins):
            return {"allowed": False, "blocked": True, "reason": "origin_not_allowed"}
        if workspace and self.policy.allowed_workspaces:
            from pathlib import Path
            root = Path(workspace).resolve()
            if not any(str(root).startswith(Path(w).resolve().as_posix()) or str(root).startswith(str(Path(w).resolve())) for w in self.policy.allowed_workspaces):
                return {"allowed": False, "blocked": True, "reason": "workspace_not_authorized"}
        level, risk_rank = self.policy.level, RISK_ORDER.get(risk, 2)
        if level == "ask":
            needs_approval = risk_rank >= 1 or not approved
        elif level == "edits":
            needs_approval = risk_rank >= 2 or (risk_rank == 1 and not approved)
        elif level == "auto":
            needs_approval = risk_rank == 3 or (action not in self.policy.preauthorized_tools and not approved)
        else:  # full_workspace: isolated workspace only; hard bans and critical risk still hold
            needs_approval = risk_rank == 3 and not approved
        if needs_approval and not approved:
            return {"allowed": False, "requires_approval": True, "reason": "founder_approval_required"}
        return {"allowed": True, "requires_approval": False}
