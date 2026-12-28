from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class PermissionPolicy:
    autonomy_level: int = 2
    allowed_tools: List[str] = field(default_factory=list)
    requires_founder_approval: List[str] = field(
        default_factory=lambda: ["production_deploy", "payment_refund", "credential_change"]
    )
    max_spend_inr: float = 0.0

    def check(self, action: str, emergency_stop: bool = False) -> Dict[str, object]:
        if emergency_stop:
            return {"allowed": False, "reason": "emergency_stop_active"}
        if action in self.requires_founder_approval:
            return {"allowed": False, "reason": "founder_approval_required"}
        return {"allowed": True, "reason": "policy_satisfied"}
