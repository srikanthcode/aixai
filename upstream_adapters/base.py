"""Shared contract for all upstream integration adapters.

Adapters never bypass Aixphonic's central permission, model gateway, task
state or audit layers; they translate between an upstream capability shape and
the existing Aixphonic runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class AdapterResult:
    ok: bool
    adapter: str
    data: Dict[str, Any]
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "adapter": self.adapter, "data": self.data, "error": self.error}


class UpstreamAdapter:
    name = "upstream"
    repo_url = ""
    commit_sha = ""
    license = ""

    def __init__(self, runtime: Any = None):
        self.runtime = runtime

    def probe(self) -> AdapterResult:
        return AdapterResult(True, self.name, {"commit_sha": self.commit_sha, "license": self.license, "runtime_bound": self.runtime is not None})

    def execute(self, action: str, arguments: Dict[str, Any]) -> AdapterResult:
        return AdapterResult(False, self.name, {}, f"unsupported_action:{action}")
