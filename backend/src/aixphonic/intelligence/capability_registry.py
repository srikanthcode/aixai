"""Capability registry: declares what the system can do and which adapter owns it."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


class CapabilityRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        data = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
        self.capabilities: List[Dict[str, Any]] = list(data.get("capabilities") or [])
        self._by_id = {c["id"]: c for c in self.capabilities if c.get("id")}

    def get(self, capability_id: str) -> Optional[Dict[str, Any]]:
        return self._by_id.get(capability_id)

    def find_adapter(self, capability_id: str, prefer_verified: bool = True) -> Optional[str]:
        cap = self.get(capability_id)
        if not cap:
            return None
        if prefer_verified and cap.get("implementation_status") not in {"implemented", "verified"}:
            return None
        return cap.get("preferred_adapter")

    def summary(self) -> Dict[str, Any]:
        by_status: Dict[str, int] = {}
        for c in self.capabilities:
            s = c.get("implementation_status", "unknown")
            by_status[s] = by_status.get(s, 0) + 1
        return {"total": len(self.capabilities), "by_status": by_status}

    def status_summary(self) -> Dict[str, Any]:
        return self.summary()

    def list(self) -> List[Dict[str, Any]]:
        return list(self.capabilities)
