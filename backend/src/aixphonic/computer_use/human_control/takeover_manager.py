"""Human takeover and seamless control transfer manager."""
from typing import Any, Dict
from aixphonic.computer_use.contracts import SessionState


class HumanTakeoverManager:
    """Prevents conflicting human and AI actions and forces re-observation on return."""

    def take_control(self, session: Dict[str, Any], reason: str = "founder_manual_takeover") -> Dict[str, Any]:
        session["state"] = SessionState.HUMAN_CONTROLLED.value
        session["ai_lease_active"] = False
        session["history"].append({"event": "human_takeover", "reason": reason})
        return session

    def return_control(self, session: Dict[str, Any], notes: str = "") -> Dict[str, Any]:
        session["state"] = SessionState.AI_CONTROLLED.value
        session["ai_lease_active"] = True
        session["requires_fresh_observation"] = True
        session["history"].append({"event": "control_returned_to_ai", "notes": notes})
        return session

    def can_ai_act(self, session: Dict[str, Any]) -> bool:
        return session.get("state") == SessionState.AI_CONTROLLED.value and bool(session.get("ai_lease_active"))
