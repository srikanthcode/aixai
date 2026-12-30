"""Intelligence-platform routes: capabilities, tools, objectives, workers, demos."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aixphonic.intelligence.capability_registry import CapabilityRegistry
from aixphonic.intelligence.objective_engine import ObjectiveEngine
from aixphonic.learning.demonstrations import DemonstrationRecorder, DemoEvent
from aixphonic.runtime.execution_router import ExecutionMode, ExecutionRouter
from aixphonic.runtime.worker_manager import ResourceAwareWorkerManager, WorkerSlot
from aixphonic.tools.unified_registry import ToolSpec, UnifiedToolRegistry


class ToolExecRequest(BaseModel):
    actor: str = "employee"
    tool: str
    arguments: Dict[str, Any] = {}
    permissions: List[str] = []
    approved: bool = False


class ObjectiveRequest(BaseModel):
    instruction: str
    assigned_employee: str = "emp-01"


class ExecutionModeRequest(BaseModel):
    context: Dict[str, Any] = {}
    vision_verified: bool = False
    emergency_stop: bool = False
    human_control_active: bool = False


class DemoCreateRequest(BaseModel):
    title: str = "demo"


class DemoEventRequest(BaseModel):
    kind: str
    target: str = ""
    text: str = ""
    url: str = ""


class DemoCompileRequest(BaseModel):
    name: str


def create_platform_router(*, root: Path, state: Dict[str, Any], scoped_fs: Any) -> APIRouter:
    router = APIRouter()
    caps = CapabilityRegistry(root / "configs" / "capabilities" / "capability_registry.yaml")
    objectives = ObjectiveEngine(str(root / "aixphonic_memory.db"))
    demos = DemonstrationRecorder()
    tool_registry = UnifiedToolRegistry()
    tool_registry.register(ToolSpec(
        name="workspace.read_file", category="filesystem", description="Read a scoped workspace file",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
        output_schema={"type": "object"}, required_permissions=("fs.read",), risk="low", resource_scope="workspace",
        timeout_seconds=10, verification_rules=("non_empty",), handler=lambda a: scoped_fs.read(a["path"]),
    ))
    exec_router = ExecutionRouter([
        ExecutionMode("official_api", 1, capability=lambda c: bool(c.get("api_endpoint"))),
        ExecutionMode("semantic_browser", 4, capability=lambda c: bool(c.get("url"))),
        ExecutionMode("visual_desktop", 7, requires_vision=True, capability=lambda c: bool(c.get("screenshot"))),
    ])
    worker_mgr = ResourceAwareWorkerManager([WorkerSlot("local", "local_worker", max_heavy=1)])

    @router.get("/v1/capabilities")
    def list_capabilities():
        return {"summary": caps.summary(), "capabilities": caps.capabilities}

    @router.get("/v1/upstream-adapters")
    def list_upstream_adapters():
        items = [
            {"name":"appubot","kind":"acp_computer_use","license":"Apache-2.0","status":"audited"},
            {"name":"open-interpreter","kind":"computer_use","license":"AGPL-3.0","status":"reference_only"},
            {"name":"openclaw","kind":"automation","license":"MIT","status":"reference_only"},
            {"name":"nanobot","kind":"agent_runtime","license":"MIT","status":"reference_only"},
            {"name":"browser-use","kind":"browser","license":"MIT","status":"reference_only"},
            {"name":"openfang","kind":"agent_runtime","license":"MIT","status":"reference_only"},
            {"name":"ui-tars-desktop","kind":"desktop","license":"Apache-2.0","status":"reference_only"},
            {"name":"mcp","kind":"tool_protocol","license":"MIT","status":"implemented"},
            {"name":"acp","kind":"agent_protocol","license":"Apache-2.0","status":"implemented"},
            {"name":"playwright","kind":"browser_driver","license":"Apache-2.0","status":"implemented"},
        ]
        return items

    @router.get("/v1/tools")
    def list_tools():
        return tool_registry.list()

    @router.post("/v1/tools/execute")
    async def execute_tool(req: ToolExecRequest):
        return await tool_registry.execute(req.actor, req.tool, req.arguments, permissions=tuple(req.permissions), approved=req.approved)

    @router.post("/v1/objectives")
    def create_objective(req: ObjectiveRequest):
        oid = objectives.create_objective(req.instruction, assigned_employee=req.assigned_employee)
        task_ids = [t["id"] for t in objectives.list_tasks(oid)]
        return {"objective_id": oid, "task_ids": task_ids}

    @router.get("/v1/objectives/{objective_id}/tasks")
    def list_objective_tasks(objective_id: str):
        tasks = objectives.list_tasks(objective_id)
        if not tasks:
            raise HTTPException(status_code=404, detail="objective_not_found")
        return tasks

    @router.post("/v1/execution/mode")
    def pick_execution_mode(req: ExecutionModeRequest):
        return exec_router.select(req.context, vision_verified=req.vision_verified, emergency_stop=req.emergency_stop or bool(state.get("emergency_stop")), human_control_active=req.human_control_active)

    @router.get("/v1/workers/status")
    def workers_status():
        s = worker_mgr.status()
        import os
        s["resources"].setdefault("cpu_count", os.cpu_count() or 1)
        s["resources"].setdefault("os", os.name)
        return s

    @router.post("/v1/demonstrations")
    def create_demo(req: DemoCreateRequest):
        return {"demo_id": demos.start(), "title": req.title}

    @router.post("/v1/demonstrations/{demo_id}/events")
    def add_demo_event(demo_id: str, req: DemoEventRequest):
        return demos.record(demo_id, DemoEvent(kind=req.kind, target=req.target, text=req.text, url=req.url))

    @router.post("/v1/demonstrations/{demo_id}/compile")
    def compile_demo(demo_id: str, req: DemoCompileRequest):
        return demos.compile_skill(demo_id, req.name)

    return router
