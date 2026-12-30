"""Metadata-driven adapters mapping upstream capabilities to Aixphonic runtime."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from upstream_adapters.base import AdapterResult, UpstreamAdapter


class CapabilityAdapter(UpstreamAdapter):
    """Concrete adapter bound to one capability and optional executor callable."""

    def __init__(self, runtime: Any = None, capability_id: str = "", executor: Optional[Callable[..., Any]] = None):
        super().__init__(runtime=runtime)
        self.capability_id = capability_id
        self.executor = executor

    def execute(self, action: str, arguments: Dict[str, Any]) -> AdapterResult:
        if action == "probe":
            return self.probe()
        if action == "capability":
            return AdapterResult(True, self.name, {"capability_id": self.capability_id, "adapter": self.name})
        if self.executor is None:
            return AdapterResult(False, self.name, {}, f"no_executor_bound:{action}")
        try:
            result = self.executor(action, arguments)
        except Exception as exc:  # noqa: BLE001
            return AdapterResult(False, self.name, {}, str(exc)[:200])
        if isinstance(result, AdapterResult):
            return result
        return AdapterResult(bool(result.get("ok", True)) if isinstance(result, dict) else True, self.name, result if isinstance(result, dict) else {"result": result})


def adapter_for(metadata: Dict[str, Any], runtime: Any = None, executor: Optional[Callable[..., Any]] = None) -> CapabilityAdapter:
    cls_map = metadata.get("classes", {})
    adapter = CapabilityAdapter(runtime=runtime, capability_id=metadata.get("capability_id", ""), executor=executor)
    adapter.name = metadata["name"]
    adapter.repo_url = metadata.get("repo_url", "")
    adapter.commit_sha = metadata.get("commit_sha", "")
    adapter.license = metadata.get("license", "")
    adapter.class_name = cls_map.get(adapter.name, type(adapter).__name__)
    return adapter
