"""Unified intelligence platform routes.

Exposes the Phase 2-8 foundation over the existing FastAPI control plane:
capability registry, upstream adapters, structured objectives, unified tool
registry, layered memory, skill registry, demonstrations, credential broker,
resource-aware workers and the execution mode router.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aixphonic.computer_use.security.autonomy import AutonomyEnforcer, AutonomyPolicy
from aixphonic.intelligence.capability_registry import CapabilityRegistry
from aixphonic.intelligence.objective_engine import ObjectiveEngine
from aixphonic.learning.demonstrations import DemonstrationRecorder, DemoEvent
from aixphonic.learning.skill_registry import ExperienceLearningEngine, SkillRegistry
from aixphonic.memory.layers import LAYERS, LayeredMemory
from aixphonic.runtime.execution_router import ExecutionMode, ExecutionRouter
from aixphonic.runtime.worker_manager import ResourceAwareWorkerManager, WorkerSlot
from aixphonic.security.credential_broker import CredentialBroker
from aixphonic.tools.unified_registry import ToolSpec, UnifiedToolRegistry
from upstream_adapters.registry import CapabilityAdapter


class ObjectiveRequest(BaseModel):
    instruction: str
    assigned_employee: Optional[str] = None
    success_criteria: Optional[List[str]] = None


class TaskRequest(BaseModel):
    objective: str
    level: str = "individual_task"
    assigned_employee: Optional[str] = None
    parent_id: Optional[str] = None
    dependencies: Optional[List[str]] = None
    required_capabilities: Optional[List[str]] = None
    verification_method: str = ""


class ToolExecuteRequest(BaseModel):
    actor: str = "employee"
    tool: str
    arguments: Dict[str, Any] = {}
    approved: bool = False
    permissions: List[str] = []
    url: Optional[str] = None
    workspace: Optional[str] = None


class MemoryWriteRequest(BaseModel):
    value: Any
    provenance: str
    confidence: float = 1.0
    access_scope: str = "company"


class SkillProposeRequest(BaseModel):
    candidate: Dict[str, Any]


class DemoStartRequest(BaseModel):
    title: str = "demonstration"


class DemoEventRequest(BaseModel):
    kind: str
    target: str = ""
    text: str = ""
    url: str = ""
    window: str = ""


class DemoCompileRequest(BaseModel):
    name: str
    description: str = ""


class CredentialPutRequest(BaseModel):
    credential_id: str
    provider: str
    scope: str
    secret: str


class RouterSelectRequest(BaseModel):
    context: Dict[str, Any] = {}
    vision_verified: bool = False
    allowed_modes: Optional[List[str]] = None


class ReserveRequest(BaseModel):
    task_id: str
    worker: str = "local"
    heavy: bool = True
    ram_mb: int = 1024


def create_intelligence_router(
    *,
    root_dir: Path,
    db_path: str,
    durable_store: Any,
    state: Dict[str, Any],
    gateway: Any,
    computer_use: Any,
    scoped_fs: Any,
    scoped_terminal: Any,
) -> APIRouter:
    router = APIRouter()
    capabilities = CapabilityRegistry(root_dir / "configs" / "capabilities" / "capability_registry.yaml")
    objectives = ObjectiveEngine(db_path, audit_fn=durable_store.record_audit)
    memory = LayeredMemory(db_path)
    skills = SkillRegistry(db_path, audit_fn=durable_store.record_audit)
    learning = ExperienceLearningEngine(skills, memory=memory)
    demos = DemonstrationRecorder()
    broker = CredentialBroker(db_path, audit_fn=durable_store.record_audit)
    workers = ResourceAwareWorkerManager(slots=[
        WorkerSlot("local", "local_worker", max_heavy=1, min_free_ram_mb=512),
        WorkerSlot("instabox", "instabox_worker", max_heavy=1, min_free_ram_mb=256),
    ])
    enforcer = AutonomyEnforcer(AutonomyPolicy(level="auto", max_steps=20), emergency_stop_fn=lambda: bool(state["emergency_stop"]))
    tools = UnifiedToolRegistry(enforcer=enforcer, audit_fn=durable_store.record_audit, credential_provider=broker.get)

    router_engine = ExecutionRouter([
        ExecutionMode("official_api", 1, capability=lambda c: bool(c.get("api_endpoint"))),
        ExecutionMode("mcp_tool", 2, capability=lambda c: bool(c.get("tool_name"))),
        ExecutionMode("native_application_api", 3, capability=lambda c: bool(c.get("app_api"))),
        ExecutionMode("semantic_browser", 4, capability=lambda c: bool(c.get("url")) and bool(c.get("browser_available"))),
        ExecutionMode("sandboxed_code", 5, capability=lambda c: bool(c.get("code_task"))),
        ExecutionMode("accessibility_desktop", 6, capability=lambda c: bool(c.get("accessibility_tree"))),
        ExecutionMode("visual_desktop", 7, requires_vision=True, capability=lambda c: bool(c.get("screenshot"))),
        ExecutionMode("recorded_workflow", 8, capability=lambda c: bool(c.get("recorded_skill"))),
        ExecutionMode("human_assisted", 9, requires_human=True),
    ])

    def _fs_read(args: Dict[str, Any]) -> Dict[str, Any]:
        return scoped_fs.read(args["path"])

    def _fs_write(args: Dict[str, Any]) -> Dict[str, Any]:
        return scoped_fs.write(args["path"], args.get("content", ""))

    def _terminal_run(args: Dict[str, Any]) -> Dict[str, Any]:
        return scoped_terminal.run(args["argv"])

    def _memory_write(args: Dict[str, Any]) -> Dict[str, Any]:
        return memory.write("company", args["key"], args["value"], provenance="unified_tool", actor="tool")

    tools.register(ToolSpec(
        name="workspace.read_file", category="filesystem",
        description="Read a file inside the authorized workspace.",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
        output_schema={"type": "object"}, required_permissions=("workspace.read",),
        risk="low", resource_scope="workspace", timeout_seconds=10,
        verification_rules=("non_empty",), handler=_fs_read,
    ))
    tools.register(ToolSpec(
        name="workspace.write_file", category="filesystem",
        description="Write a file inside the authorized workspace.",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path"]},
        output_schema={"type": "object"}, required_permissions=("workspace.write",),
        risk="medium", resource_scope="workspace", timeout_seconds=10,
        verification_rules=("result_is_dict",), handler=_fs_write,
    ))
    tools.register(ToolSpec(
        name="workspace.terminal", category="terminal",
        description="Run an allowlisted command inside the authorized workspace.",
        input_schema={"type": "object", "properties": {"argv": {"type": "array"}}, "required": ["argv"]},
        output_schema={"type": "object"}, required_permissions=("terminal.run",),
        risk="high", resource_scope="workspace", timeout_seconds=60,
        retry_policy={"max_attempts": 1, "backoff_seconds": 0}, handler=_terminal_run,
    ))
    tools.register(ToolSpec(
        name="memory.write_company", category="company_memory",
        description="Write a provenance-tagged company memory record.",
        input_schema={"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "object"}}, "required": ["key", "value"]},
        output_schema={"type": "object"}, required_permissions=("memory.write",),
        risk="low", resource_scope="company", timeout_seconds=5, handler=_memory_write,
    ))

    @router.get("/v1/capabilities")
    def list_capabilities() -> Dict[str, Any]:
        return {"summary": capabilities.status_summary(), "capabilities": capabilities.list()}

    @router.get("/v1/upstream-adapters")
    def list_adapters() -> List[Dict[str, Any]]:
        rows = []
        for pkg in sorted((root_dir / "upstream_adapters").iterdir()):
            if not pkg.is_dir() or pkg.name.startswith("_"):
                continue
            adapter = CapabilityAdapter(runtime=computer_use)
            adapter.name = pkg.name
            adapter.capability_id = pkg.name
            rows.append({"adapter": pkg.name, "status": "adapter_bound", "probe": adapter.probe().to_dict()})
        return rows

    @router.post("/v1/objectives")
    def create_objective(req: ObjectiveRequest) -> Dict[str, Any]:
        oid = objectives.create_objective(req.instruction, req.success_criteria, assigned_employee=req.assigned_employee)
        tasks = objectives.list_tasks(oid)
        durable_store.record_audit("founder", "objective_created", oid, "ok", f"tasks={len(tasks)}")
        return {"objective_id": oid, "task_ids": [t["id"] for t in tasks], "tasks": tasks}

    @router.post("/v1/objectives/{objective_id}/tasks")
    def add_objective_task(objective_id: str, req: TaskRequest) -> Dict[str, Any]:
        payload = req.model_dump()
        objective = payload.pop("objective")
        tid = objectives.add_task(objective_id, objective=objective, **payload)
        return {"task_id": tid, "task": objectives.get_task(tid)}

    @router.get("/v1/objectives/{objective_id}/tasks")
    def list_objective_tasks(objective_id: str) -> List[Dict[str, Any]]:
        return objectives.list_tasks(objective_id)

    @router.get("/v1/tools")
    def list_unified_tools(category: Optional[str] = None) -> List[Dict[str, Any]]:
        return tools.list_tools(category)

    @router.post("/v1/tools/execute")
    async def execute_unified_tool(req: ToolExecuteRequest) -> Dict[str, Any]:
        res = await tools.execute(
            req.actor, req.tool, req.arguments,
            approved=req.approved, permissions=tuple(req.permissions),
            url=req.url, workspace=req.workspace,
        )
        if state["emergency_stop"]:
            raise HTTPException(status_code=423, detail="Emergency stop is active.")
        return res

    @router.post("/v1/intelligence/memory/{layer}/{key}")
    def write_memory(layer: str, key: str, req: MemoryWriteRequest) -> Dict[str, Any]:
        if layer not in LAYERS:
            raise HTTPException(status_code=400, detail="unknown_memory_layer")
        return memory.write(layer, key, req.value, provenance=req.provenance, confidence=req.confidence, access_scope=req.access_scope)

    @router.get("/v1/intelligence/memory/{layer}")
    def list_memory(layer: str, actor: str = "employee") -> List[Dict[str, Any]]:
        if layer not in LAYERS:
            raise HTTPException(status_code=400, detail="unknown_memory_layer")
        return memory.list(layer, actor=actor)

    @router.get("/v1/intelligence/memory/search/{query}")
    def search_memory(query: str, layers: Optional[str] = None) -> List[Dict[str, Any]]:
        layer_list = layers.split(",") if layers else None
        return memory.search(query, layers=layer_list)

    @router.get("/v1/skills")
    def list_skills(include_pending: bool = False) -> List[Dict[str, Any]]:
        return skills.list_skills(include_pending=include_pending)

    @router.post("/v1/skills/propose")
    def propose_skill(req: SkillProposeRequest) -> Dict[str, Any]:
        return skills.propose(req.candidate)

    @router.post("/v1/skills/{skill_id}/test")
    def test_skill(skill_id: str, passed: bool) -> Dict[str, Any]:
        return skills.record_test(skill_id, passed)

    @router.post("/v1/skills/{skill_id}/approve")
    def approve_skill(skill_id: str, activate_previous: bool = False) -> Dict[str, Any]:
        return skills.approve(skill_id, activate_previous=activate_previous)

    @router.post("/v1/skills/{skill_id}/retire")
    def retire_skill(skill_id: str) -> Dict[str, Any]:
        return skills.retire(skill_id)

    @router.post("/v1/demonstrations")
    def start_demonstration(req: DemoStartRequest) -> Dict[str, Any]:
        return {"demo_id": demos.start(), "title": req.title}

    @router.post("/v1/demonstrations/{demo_id}/events")
    def record_demonstration_event(demo_id: str, req: DemoEventRequest) -> Dict[str, Any]:
        return demos.record(demo_id, DemoEvent(**req.model_dump()))

    @router.post("/v1/demonstrations/{demo_id}/compile")
    def compile_demonstration(demo_id: str, req: DemoCompileRequest) -> Dict[str, Any]:
        compiled = demos.compile_skill(demo_id, req.name, req.description)
        if not compiled.get("ok"):
            return compiled
        proposed = skills.propose(compiled["candidate"])
        return {**compiled, "skill": proposed}

    @router.post("/v1/credentials")
    def store_credential(req: CredentialPutRequest) -> Dict[str, Any]:
        try:
            return broker.put(req.credential_id, req.provider, req.scope, req.secret)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @router.get("/v1/credentials")
    def list_credentials() -> Dict[str, Any]:
        return {"configured": broker.configured, "credentials": broker.list_metadata()}

    @router.post("/v1/credentials/{credential_id}/revoke")
    def revoke_credential(credential_id: str) -> Dict[str, Any]:
        return broker.revoke(credential_id)

    @router.get("/v1/workers/status")
    def workers_status() -> Dict[str, Any]:
        return workers.status()

    @router.post("/v1/workers/reserve")
    def reserve_worker(req: ReserveRequest) -> Dict[str, Any]:
        return workers.reserve(req.task_id, req.worker, req.heavy, req.ram_mb)

    @router.post("/v1/workers/{task_id}/release")
    def release_worker(task_id: str, worker: str = "local") -> Dict[str, Any]:
        return {"released": workers.release(task_id, worker)}

    @router.post("/v1/execution/mode")
    def select_execution_mode(req: RouterSelectRequest) -> Dict[str, Any]:
        return router_engine.select(
            req.context,
            emergency_stop=bool(state["emergency_stop"]),
            vision_verified=req.vision_verified,
            allowed_modes=req.allowed_modes,
        )

    return router
