"""Teach-a-task demonstrations: bounded, redacted event capture and skill compile."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_-]+|ghp_[A-Za-z0-9]+|token=[^&\s]+|password[^\s]*)", re.I)


@dataclass
class DemoEvent:
    kind: str
    target: str = ""
    text: str = ""
    url: str = ""
    window: str = ""
    meta: Dict[str, Any] = field(default_factory=dict)

    def __init__(self, kind: str, target: str = "", text: str = "", url: str = "", window: str = "", meta: Dict[str, Any] | None = None, **kwargs):
        self.kind = kind
        self.target = target
        self.text = text
        self.url = url
        self.window = window
        self.meta = meta or {}
        if kwargs:
            self.meta.update(kwargs)


class DemonstrationRecorder:
    def __init__(self, max_events: int = 200):
        self.max_events = max_events
        self._demos: Dict[str, List[Dict[str, Any]]] = {}

    def start(self) -> str:
        demo_id = f"demo_{uuid.uuid4().hex[:10]}"
        self._demos[demo_id] = []
        return demo_id

    def record(self, demo_id: str, event: DemoEvent) -> Dict[str, Any]:
        events = self._demos.get(demo_id)
        if events is None:
            return {"ok": False, "reason": "demo_not_found"}
        if event.kind.lower() in {"password", "secret", "credential"}:
            return {"ok": False, "reason": "sensitive_event_blocked"}
        if len(events) >= self.max_events:
            return {"ok": False, "reason": "event_budget_exceeded"}
        text = SECRET_RE.sub("[REDACTED]", event.text or "")
        events.append({"kind": event.kind, "target": event.target, "text": text, "url": event.url, "meta": event.meta})
        return {"ok": True, "count": len(events)}

    def compile_skill(self, demo_id: str, name: str, description: str = "") -> Dict[str, Any]:
        events = self._demos.get(demo_id)
        if events is None:
            return {"ok": False, "reason": "demo_not_found"}
        variables = []
        steps = []
        for ev in events:
            step = {"action": f"ui.{ev['kind']}", "target": ev.get("target", "")}
            if ev.get("text"):
                step["value"] = ev["text"]
                variables.append("input_description")
            if ev.get("url"):
                step["url"] = ev["url"]
            steps.append(step)
        variables = sorted(set(variables)) or ["input_description"]
        candidate = {"name": name, "version": "1.0.0", "description": description or name, "approval_status": "pending", "variables": variables, "execution_steps": steps}
        return {
            "ok": True,
            "variables": variables,
            "candidate": candidate,
            "skill": candidate,
        }
