"""Deterministic execution mode router (API > semantic browser > visual > human)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ExecutionMode:
    name: str
    cost: int
    requires_vision: bool = False
    requires_human: bool = False
    capability: Callable[[Dict[str, Any]], bool] = lambda ctx: True


class ExecutionRouter:
    def __init__(self, modes: List[ExecutionMode]):
        self.modes = list(modes)

    def select(self, context: Dict[str, Any], *, vision_verified: bool = False, emergency_stop: bool = False, human_control_active: bool = False, allowed_modes=None, **kwargs) -> Dict[str, Any]:
        if emergency_stop:
            return {"selected": None, "reason": "emergency_stop"}
        if human_control_active:
            return {"selected": "human_assisted", "reason": "human_control_active"}
        candidates = []
        for m in sorted(self.modes, key=lambda x: x.cost):
            if m.requires_vision and not vision_verified:
                continue
            if m.capability(context):
                candidates.append(m)
        if not candidates:
            if any(m.requires_vision and m.capability(context) for m in self.modes) and not vision_verified:
                return {"selected": "human_assisted", "reason": "vision_unverified"}
            return {"selected": "human_assisted", "reason": "no_capable_mode"}
        return {"selected": candidates[0].name, "cost": candidates[0].cost}
