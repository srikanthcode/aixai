"""Resource-aware worker slot manager."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class WorkerSlot:
    name: str
    kind: str
    max_heavy: int = 1
    min_free_ram_mb: int = 1024
    active_heavy: int = 0
    tasks: List[str] = field(default_factory=list)


class ResourceAwareWorkerManager:
    def __init__(self, slots: List[WorkerSlot], resource_probe: Callable[[], Dict[str, Any]] | None = None):
        self.slots = {s.name: s for s in slots}
        self.resource_probe = resource_probe or (lambda: {"available_ram_mb": 8192, "disk_free_mb": 10000, "cpu_count": 4, "os": "unknown"})

    def reserve(self, task_id: str, ram_mb: int = 512, heavy: bool = True) -> Dict[str, Any]:
        res = self.resource_probe()
        available_ram = int(res.get("available_ram_mb", 0))
        if available_ram < ram_mb or available_ram < max((s.min_free_ram_mb for s in self.slots.values()), default=0):
            return {"ok": False, "reason": "insufficient_free_ram", "available_ram_mb": available_ram}
        for slot in self.slots.values():
            if not heavy or slot.active_heavy < slot.max_heavy:
                if heavy:
                    slot.active_heavy += 1
                slot.tasks.append(task_id)
                return {"ok": True, "slot": slot.name}
        return {"ok": False, "reason": "heavy_slot_capacity_reached"}

    def release(self, task_id: str) -> bool:
        for slot in self.slots.values():
            if task_id in slot.tasks:
                slot.tasks.remove(task_id)
                if slot.active_heavy > 0:
                    slot.active_heavy -= 1
                return True
        return False

    def status(self) -> Dict[str, Any]:
        res = self.resource_probe()
        return {
            "resources": res,
            "slots": {name: {"kind": s.kind, "active_heavy": s.active_heavy, "max_heavy": s.max_heavy, "tasks": list(s.tasks)} for name, s in self.slots.items()},
        }
