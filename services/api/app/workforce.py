"""Workforce & Computer-Use routes: human-like employee chat, profiles,
closed-loop agent runs, and isolated workspace file tools."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aixphonic.agents.persona import profile_for
from aixphonic.computer_use.execution.agent_runner import ClosedLoopRunner
from aixphonic.computer_use.security.autonomy import AutonomyEnforcer


class EmployeeChatRequest(BaseModel):
    message: str


class AgentRunRequest(BaseModel):
    max_steps: Optional[int] = None


class WorkspaceFileRequest(BaseModel):
    path: str
    content: str = ""


def create_workforce_router(
    *,
    computer_use: Any,
    gateway: Any,
    durable_store: Any,
    state: Dict[str, Any],
    scoped_fs: Any,
    scoped_terminal: Any,
    desktop_driver: Any,
    employee_chat: Any,
    executive_chain: List[str],
) -> APIRouter:
    router = APIRouter()

    @router.post("/v1/computer-use/sessions/{session_id}/run")
    async def run_computer_session(session_id: str, req: AgentRunRequest | None = None) -> Dict[str, Any]:
        """Closed-loop model-driven execution: Observe -> Plan -> Authorize -> Execute -> Verify."""
        if session_id not in computer_use.sessions:
            raise HTTPException(status_code=404, detail="Computer session not found")
        if state["emergency_stop"]:
            raise HTTPException(status_code=423, detail="Emergency stop is active.")
        gate = AutonomyEnforcer(emergency_stop_fn=lambda: state["emergency_stop"])
        decision = gate.check("computer.session.run", risk="medium", actor="founder", approved=True)
        if not decision.get("allowed"):
            raise HTTPException(status_code=403, detail=decision.get("reason", "blocked"))
        runner = ClosedLoopRunner(
            runtime=computer_use,
            gateway=gateway,
            fallback_chain=executive_chain,
            terminal=scoped_terminal,
            filesystem=scoped_fs,
            desktop=desktop_driver,
        )
        result = await runner.run(session_id, max_steps=req.max_steps if req else None)
        durable_store.record_audit(
            "computer_use",
            "agent_run",
            session_id,
            result.status,
            f"steps={len(result.steps)} verified={result.verified} model={result.model_used}",
        )
        return result.to_dict()

    @router.get("/v1/employees/{employee_id}/profile")
    def get_employee_profile(employee_id: str) -> Dict[str, Any]:
        p = profile_for(employee_id)
        return {
            "employee_id": p.employee_id,
            "slug": p.slug,
            "name": p.name,
            "department": p.department,
            "role": p.role,
            "personality": p.personality,
            "speech_style": p.speech_style,
            "greeting": p.greeting,
            "model": p.model,
            "tools": p.tools,
            "autonomy_level": p.autonomy_level,
        }

    @router.post("/v1/employees/{employee_id}/chat")
    async def chat_with_employee(employee_id: str, req: EmployeeChatRequest) -> Dict[str, Any]:
        if state["emergency_stop"] and any(
            w in req.message.lower() for w in ("run", "execute", "build", "deploy", "fix", "make", "create")
        ):
            raise HTTPException(status_code=423, detail="Emergency stop is active. Execution is blocked.")
        return await employee_chat.chat(employee_id, req.message)

    @router.get("/v1/workspace/files")
    def list_workspace_files() -> List[Dict[str, Any]]:
        root = scoped_fs.root
        out: List[Dict[str, Any]] = []
        for p in sorted(root.rglob("*")):
            if p.is_file() and len(out) < 400:
                out.append({"path": str(p.relative_to(root)).replace("\\", "/"), "bytes": p.stat().st_size})
        return out

    @router.get("/v1/workspace/file")
    def read_workspace_file(path: str) -> Dict[str, Any]:
        return scoped_fs.read(path)

    @router.post("/v1/workspace/file")
    def write_workspace_file(req: WorkspaceFileRequest) -> Dict[str, Any]:
        if state["emergency_stop"]:
            raise HTTPException(status_code=423, detail="Emergency stop is active.")
        gate = AutonomyEnforcer(emergency_stop_fn=lambda: state["emergency_stop"])
        decision = gate.check("fs.write", risk="medium", actor="founder", approved=True, workspace=str(scoped_fs.root))
        if not decision.get("allowed"):
            raise HTTPException(status_code=403, detail=decision.get("reason", "blocked"))
        res = scoped_fs.write(req.path, req.content)
        durable_store.record_audit("founder", "workspace_write", req.path, "ok" if res.get("ok") else "blocked", "")
        return res

    @router.post("/v1/workspace/terminal")
    def run_workspace_terminal(payload: Dict[str, Any]) -> Dict[str, Any]:
        if state["emergency_stop"]:
            raise HTTPException(status_code=423, detail="Emergency stop is active.")
        argv = payload.get("argv")
        if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
            raise HTTPException(status_code=400, detail="argv must be a list of strings")
        gate = AutonomyEnforcer(emergency_stop_fn=lambda: state["emergency_stop"])
        decision = gate.check("terminal.run", risk="high", actor="founder", approved=True, workspace=str(scoped_fs.root))
        if not decision.get("allowed"):
            raise HTTPException(status_code=403, detail=decision.get("reason", "blocked"))
        res = scoped_terminal.run(argv)
        durable_store.record_audit("founder", "workspace_terminal", " ".join(argv)[:160], "ok" if res.get("ok") else "blocked", "")
        return res

    @router.get("/v1/desktop/windows")
    def list_desktop_windows() -> Dict[str, Any]:
        return desktop_driver.list_windows()

    return router
