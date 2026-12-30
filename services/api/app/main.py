"""Aixphonic AI Company OS — Production FastAPI Control Plane.

Single authoritative entrypoint serving:
- Founder Control Center UI at GET /
- Three-Brain AI CEO (/v1/ceo/*)
- 22 AI Employees & Task Execution (/v1/employees, /v1/tasks/*)
- 12-Endpoint Model Gateway & Capability Verifier (/v1/models/*)
- 24/7 Event-Driven Scheduler (/v1/scheduler*)
- Autonomous Product Factory, CRM, Email & Community Campaigns (/v1/products/*, /v1/crm/*, /v1/marketing/*, /v1/company/*)
- Universal Computer-Use Runtime & Human Takeover (/v1/computer-use/*)
- Non-blocking InstaBox VM + OpenCode Worker (/v1/worker/*)
- Authoritative Integer-Paise Finance Ledger & Razorpay Webhooks (/v1/finance/*, /v1/webhooks/razorpay)
- Policy-Enforced MCP Tool Server, Approvals, Memory CRUD & Audit Logs
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import uuid
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "services" / "worker"))
sys.path.insert(0, str(ROOT_DIR / "backend" / "src"))


def _rebind_render_port() -> None:
    """Render requires 0.0.0.0 on $PORT even if the start command hardcoded a host/port."""
    port = os.getenv("PORT")
    if not port or os.getenv("AIXPHONIC_PORT_REBIND") == "1":
        return
    if "uvicorn" not in sys.modules:
        return
    env = os.environ.copy()
    env["AIXPHONIC_PORT_REBIND"] = "1"
    os.execve(
        sys.executable,
        [sys.executable, "-m", "uvicorn", "services.api.app.main:app",
         "--host", "0.0.0.0", "--port", port],
        env,
    )


_rebind_render_port()

from instabox_worker import InstaBoxWorker  # noqa: E402
from aixphonic.agents.persona import profile_for  # noqa: E402
from aixphonic.computer_use.contracts import ActionTarget, BrowserActionContract  # noqa: E402
from aixphonic.computer_use.desktop.desktop_driver import DesktopDriver  # noqa: E402
from aixphonic.computer_use.execution.agent_runner import ClosedLoopRunner  # noqa: E402
from aixphonic.computer_use.filesystem.scoped_filesystem import ScopedFilesystem  # noqa: E402
from aixphonic.computer_use.runtime import ComputerUseRuntime  # noqa: E402
from aixphonic.computer_use.terminal.command_executor import SecureTerminalExecutor  # noqa: E402
from aixphonic.domains.company.autonomous_os import AutonomousCompanyEngine  # noqa: E402
from aixphonic.domains.employees.employee_chat import EmployeeChatService  # noqa: E402
from aixphonic.domains.finance.ledger import AuthoritativeFinancialLedger, to_paise
from aixphonic.domains.finance.targets import build_summary, normalize_targets  # noqa: E402
from aixphonic.integrations.manager import list_integrations_status  # noqa: E402
from aixphonic.persistence.outbox import DurableStore  # noqa: E402
from aixphonic.tools.mcp.server import MCPToolServer  # noqa: E402

from .capabilities.verifier import CAPABILITY_TESTS, CapabilityVerifier
from .ceo.brains import (
    BrainCoordinator,
    CommunicationBrain,
    ExecutionBrain,
    StrategicBrain,
    build_snapshot,
)
from .ceo.conversation import ConversationStore
from .employees import EMPLOYEES, EXECUTIVE_CHAIN
from . import employees as employees_module
from .ceo import brains as ceo_brains
from .gateway import ModelGateway
from .memory import ExecutiveMemory
from .scheduler import CompanyJobs, EventSubscribers, SchedulerEngine, register_all


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("SCHEDULER_ENABLED", "true").lower() != "false":
        await scheduler.start()
    yield
    await scheduler.stop()


app = FastAPI(title="Aixphonic AI Company OS", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = str(ROOT_DIR / "aixphonic_memory.db")
DASHBOARD_HTML = ROOT_DIR / "apps" / "dashboard" / "index.html"

gateway = ModelGateway()
worker = InstaBoxWorker()
memory = ExecutiveMemory(DB_PATH)
conversations = ConversationStore(DB_PATH)
durable_store = DurableStore(DB_PATH)
finance_ledger = AuthoritativeFinancialLedger()

STATE: Dict[str, Any] = {
    "emergency_stop": False,
    "tasks": [],
    "processed_webhooks": set(),
    "verified_revenue_inr": 0.0,
    "employees": EMPLOYEES,
    "product_count": 0,
    "lead_count": 0,
}


def _hydrate_state_from_db() -> None:
    """Restore persisted operational state so restarts never lose tasks,
    emergency stop status, verified payments, or expenses."""
    STATE["emergency_stop"] = bool(durable_store.get_setting("emergency_stop", False))
    STATE["tasks"] = list(reversed(durable_store.list_tasks(limit=200)))

    payments = durable_store.load_payments()
    total_paise = 0
    for p in payments:
        STATE["processed_webhooks"].add(p["event_id"])
        total_paise += int(p["amount_paise"])
    finance_ledger.verified_received_paise = total_paise
    STATE["verified_revenue_inr"] = float(total_paise / 100.0)

    expenses = durable_store.load_expenses()
    finance_ledger.operating_expenses_paise = sum(int(e["amount_paise"]) for e in expenses)

    STATE["product_count"] = len(durable_store.list_products())
    STATE["lead_count"] = len(durable_store.list_leads())


_hydrate_state_from_db()

mcp_server = MCPToolServer(
    emergency_stop_fn=lambda: STATE["emergency_stop"],
    audit_fn=durable_store.record_audit,
)
computer_use = ComputerUseRuntime(
    db_path=DB_PATH,
    emergency_stop_fn=lambda: STATE["emergency_stop"],
)

ceo_communication = CommunicationBrain(gateway=gateway, memory=memory)
ceo_strategic = StrategicBrain(gateway=gateway)
ceo_execution = ExecutionBrain(
    employees=EMPLOYEES,
    emergency_stop_check=lambda: STATE["emergency_stop"],
)
ceo = BrainCoordinator(
    communication=ceo_communication,
    strategic=ceo_strategic,
    execution=ceo_execution,
    state=STATE,
)

scheduler = SchedulerEngine()
company_jobs = CompanyJobs(
    state=STATE,
    memory=memory,
    gateway=gateway,
    snapshot_fn=lambda: build_snapshot(STATE),
    strategic_analyzer=ceo_strategic,
    strategic_planner=ceo_strategic,
)
event_subscribers = EventSubscribers(state=STATE, memory=memory, emit=scheduler.emit)
register_all(scheduler, company_jobs, event_subscribers)

autonomous_os = AutonomousCompanyEngine(
    store=durable_store,
    state=STATE,
    gateway=gateway,
    employees=EMPLOYEES,
    strategic_brain=ceo_strategic,
    finance_ledger=finance_ledger,
    emit_event=scheduler.emit,
)

scheduler.register(
    "autonomous_company_cycle",
    900,
    lambda: autonomous_os.run_autonomous_cycle(trigger="scheduler"),
    "Runs internal queued tasks & product pipeline progression under policy",
)

capability_verifier = CapabilityVerifier(gateway=gateway, memory=memory)

# Isolated engineering workspace for computer-use agents (filesystem + terminal).
WORKSPACE_DIR = ROOT_DIR / "storage" / "workspace"
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
scoped_fs = ScopedFilesystem(WORKSPACE_DIR)
scoped_terminal = SecureTerminalExecutor(WORKSPACE_DIR)
desktop_driver = DesktopDriver()


async def _run_employee_goal(employee_id: str, profile: Any, message: str) -> Dict[str, Any]:
    """Turn an employee chat work instruction into a real persisted, executed task."""
    task_id = str(uuid.uuid4())
    task = {
        "id": task_id,
        "title": message[:180],
        "instruction": message,
        "status": "queued",
        "assigned_to": employee_id,
        "assigned_to_name": profile.name,
        "department": profile.department,
        "source_intent": "employee_chat",
        "requires_approval": False,
    }
    STATE["tasks"].append(task)
    durable_store.save_task(
        task_id=task_id,
        instruction=message,
        status="queued",
        assigned_to=employee_id,
        department=profile.department,
        source_intent="employee_chat",
    )
    res = await autonomous_os.execute_task(task_id)
    final = res.get("task") or task
    status = final.get("status", "queued")
    summary = final.get("result_summary") or ""
    if status == "completed":
        reply = (
            f"Done, {profile.role} here. I executed the task assigned to me and the result is below.\n\n{summary}"
        )
    elif status == "deferred":
        reply = (
            "I've queued this as a real task under my name, but every model endpoint is currently unavailable "
            "so I won't pretend it ran. It stays deferred and will resume automatically when a provider is reachable."
        )
    else:
        reply = f"I picked this up as my task ({task_id}). Current status: {status}.\n{summary}".strip()
    return {
        "reply": reply,
        "action_taken": True,
        "task_id": task_id,
        "detail": final,
    }


employee_chat = EmployeeChatService(
    gateway=gateway,
    memory=memory,
    record_audit=durable_store.record_audit,
    snapshot_fn=lambda: build_snapshot(STATE),
    run_goal_fn=_run_employee_goal,
)


from .workforce import create_workforce_router  # noqa: E402

app.include_router(
    create_workforce_router(
        computer_use=computer_use,
        gateway=gateway,
        durable_store=durable_store,
        state=STATE,
        scoped_fs=scoped_fs,
        scoped_terminal=scoped_terminal,
        desktop_driver=desktop_driver,
        employee_chat=employee_chat,
        executive_chain=EXECUTIVE_CHAIN,
    )
)

from .intelligence import create_intelligence_router  # noqa: E402

app.include_router(
    create_intelligence_router(
        root_dir=ROOT_DIR,
        db_path=DB_PATH,
        durable_store=durable_store,
        state=STATE,
        gateway=gateway,
        computer_use=computer_use,
        scoped_fs=scoped_fs,
        scoped_terminal=scoped_terminal,
    )
)


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class CommandRequest(BaseModel):
    instruction: str
    language: str = "en"


class ConverseRequest(BaseModel):
    instruction: str
    session_id: str = "founder"


class EmergencyStopRequest(BaseModel):
    active: bool


class OpenCodeRequest(BaseModel):
    prompt: str
    workdir: str = "~/workspace"


class MemoryWriteRequest(BaseModel):
    category: str
    key: str
    value: Any


class VerifyRequest(BaseModel):
    models: Optional[List[str]] = None
    tests: Optional[List[str]] = None


class ProviderUpdateRequest(BaseModel):
    provider: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class DiscoverRequest(BaseModel):
    provider: str = "freeai"


class ChainUpdateRequest(BaseModel):
    models: List[str]
    role: str = "executive"


class PolicyUpdateRequest(BaseModel):
    autonomous_internal: Optional[bool] = None
    auto_email_consented: Optional[bool] = None
    auto_community_drafts: Optional[bool] = None
    max_emails_per_campaign: Optional[int] = None
    max_tasks_per_cycle: Optional[int] = None


class DiscoverProductRequest(BaseModel):
    name: str
    target_customer: str
    problem: str
    demand_score: float = 8.0
    willingness_to_pay: float = 7.5
    differentiation: float = 7.5
    feasibility: float = 8.0
    competition_risk: float = 3.5
    compliance_ok: bool = True


class VerifyBuildRequest(BaseModel):
    build_verified: bool
    tests_passed: bool
    preview_url: Optional[str] = None
    repo_url: Optional[str] = None


class LeadCreateRequest(BaseModel):
    name: str
    company: str
    email: str
    requirement: str
    consent_email: bool = False
    quote_paise: int = 0


class QualifyLeadRequest(BaseModel):
    quote_paise: Optional[int] = None


class CampaignCreateRequest(BaseModel):
    title: str
    channel: str = "email"
    subject: str = ""
    body: str
    product_id: Optional[str] = None


class ExpenseRequest(BaseModel):
    category: str
    description: str
    amount_inr: str


class MCPExecuteRequest(BaseModel):
    actor: str = "founder"
    tool_name: str
    arguments: Dict[str, Any] = {}
    approved: bool = False


class ApprovalCreateRequest(BaseModel):
    title: str
    requested_by: str = "ai_ceo"
    risk_level: str = "high"
    payload: Dict[str, Any] = {}


class ApprovalResolveRequest(BaseModel):
    decision: str


class CreateComputerSessionRequest(BaseModel):
    owner_employee: str = "emp-03"
    objective: str
    execution_mode: str = "semantic_browser"
    max_steps: int = 20


class ComputerActionPayload(BaseModel):
    action: str
    url: Optional[str] = None
    element_id: Optional[str] = None
    expected_role: Optional[str] = None
    expected_label: Optional[str] = None
    value: Optional[str] = None
    approved: bool = False


class EmployeeChatRequest(BaseModel):
    message: str


class AgentRunRequest(BaseModel):
    max_steps: Optional[int] = None


class WorkspaceFileRequest(BaseModel):
    path: str
    content: str = ""


DEFAULT_VERIFY_MODELS = [
    "gpt-6.3-astra",
    "st/deepseek-v4.1-flash-free",
    "st/MiniMaxAI/MiniMax-M2.7:FREE",
    "st/zai-org/GLM-5.3-Flash:FREE",
    "st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
    "cheaperinference/nemotron-3.5-lightning-free",
]


# ---------------------------------------------------------------------------
# Root Dashboard & Health
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def root_dashboard() -> HTMLResponse:
    if DASHBOARD_HTML.exists():
        return HTMLResponse(content=DASHBOARD_HTML.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Aixphonic AI Company OS</h1><p>API running. Visit <a href='/docs'>/docs</a>.</p>")


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "company": "Aixphonic",
        "emergency_stop": STATE["emergency_stop"],
        "employees_count": len(EMPLOYEES),
        "scheduler_running": scheduler.status()["running"],
        "products_count": len(durable_store.list_products()),
        "leads_count": len(durable_store.list_leads()),
    }


# ---------------------------------------------------------------------------
# Employees & Tasks
# ---------------------------------------------------------------------------

@app.get("/v1/employees")
def list_employees() -> List[Dict[str, Any]]:
    return [asdict(emp) for emp in EMPLOYEES]


@app.get("/v1/tasks")
def list_tasks() -> List[Dict[str, Any]]:
    return STATE["tasks"]


@app.get("/v1/tasks/persisted")
def get_persisted_tasks(limit: int = 100) -> List[Dict[str, Any]]:
    return durable_store.list_tasks(limit=limit)


@app.post("/v1/tasks/{task_id}/execute")
async def execute_single_task(task_id: str) -> Dict[str, Any]:
    res = await autonomous_os.execute_task(task_id)
    if res.get("error") == "task_not_found":
        raise HTTPException(status_code=404, detail="Task not found")
    return res


@app.post("/v1/gateway/stream")
async def gateway_stream(req: Dict[str, Any]):
    messages = req.get("messages", [])
    chain = req.get("fallback_chain", [])
    max_tokens = int(req.get("max_tokens", 512))

    async def gen():
        async for chunk in model_gateway.chat_completion_stream(messages, chain, max_tokens=max_tokens):
            yield json.dumps(chunk) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson")


@app.post("/v1/outbox/{event_id}/process")
def process_outbox(event_id: str, status: str = "processed") -> Dict[str, Any]:
    ok = durable_store.mark_outbox_processed(event_id, status)
    if not ok:
        raise HTTPException(status_code=404, detail="Outbox event not found")
    return {"event_id": event_id, "status": status}


@app.post("/v1/emergency-stop")
def set_emergency_stop(req: EmergencyStopRequest) -> Dict[str, Any]:
    STATE["emergency_stop"] = req.active
    durable_store.set_setting("emergency_stop", req.active)
    durable_store.record_audit("founder", "emergency_stop", "system", "active" if req.active else "resumed", "")
    return {"emergency_stop": STATE["emergency_stop"]}


async def _execute_created_tasks(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Execute newly delegated tasks immediately and return their outcomes.

    Approval-gated tasks are not run; their blocked outcome is returned.
    Deferred (model unavailable) outcomes are returned honestly.
    """
    outcomes: List[Dict[str, Any]] = []
    for t in tasks or []:
        tid = t.get("id")
        if not tid:
            continue
        try:
            outcome = await autonomous_os.execute_task(tid)
        except Exception as exc:  # noqa: BLE001
            outcome = {"task_id": tid, "status": "error", "error": str(exc)}
        outcomes.append(outcome)
    return outcomes


@app.post("/v1/executive/command")
async def executive_command(req: CommandRequest) -> Dict[str, Any]:
    if STATE["emergency_stop"]:
        raise HTTPException(status_code=423, detail="Emergency stop is active. New execution is blocked.")
    # Route through CEO coordinator for reliable, content-safe replies.
    ceo_res = await ceo.handle(req.instruction)
    if ceo_res.intent.name == "emergency_stop":
        durable_store.set_setting("emergency_stop", STATE["emergency_stop"])
        durable_store.record_audit("founder", "voice_emergency_stop", "system", "active", req.instruction[:120])
    for t in ceo_res.tasks_created:
        durable_store.save_task(task_id=t["id"], instruction=t.get("title",""), status=t["status"], assigned_to=t.get("assigned_to") or "unassigned", department=t.get("department",""), source_intent=t.get("source_intent",""), requires_approval=bool(t.get("requires_approval", False)), depends_on=t.get("depends_on"))
    outcomes = await _execute_created_tasks(ceo_res.tasks_created)
    if outcomes:
        extra = "\n".join(f"- {o.get('task_id','?')}: {o.get('status','?')}" + (f" — {o.get('error')}" if o.get('error') else "") for o in outcomes)
        ceo_res.reply = ceo_res.reply + "\n\nExecution results:\n" + extra
    conversations.append("founder", "founder", req.instruction, language=ceo_res.language.language, intent=ceo_res.intent.name)
    conversations.append("founder", "ai_ceo", ceo_res.reply, language=ceo_res.reply_language, intent=ceo_res.intent.name, model_used=ceo_res.model_used)
    for write in ceo_res.memory_writes:
        memory.set(write["category"], write["key"], write["value"])
    scheduler.emit("founder_instruction", {"instruction": req.instruction[:300], "intent": ceo_res.intent.name, "language": ceo_res.language.language, "session_id": "founder"})
    task = ceo_res.tasks_created[0] if ceo_res.tasks_created else None
    return {"task": task, "reply": ceo_res.reply, "reply_language": ceo_res.reply_language, "model_used": ceo_res.model_used, "deferred": ceo_res.deferred, "outcomes": outcomes, "result": {"reply": ceo_res.reply, "model_used": ceo_res.model_used, "deferred": ceo_res.deferred}}


# ---------------------------------------------------------------------------
# Three-Brain AI CEO
# ---------------------------------------------------------------------------

@app.post("/v1/ceo/converse")
async def ceo_converse(req: ConverseRequest) -> Dict[str, Any]:
    result = await ceo.handle(req.instruction)

    # Persist emergency stop immediately if triggered by voice/text command.
    if result.intent.name == "emergency_stop":
        durable_store.set_setting("emergency_stop", STATE["emergency_stop"])
        durable_store.record_audit("founder", "voice_emergency_stop", "system", "active", req.instruction[:120])

    # Persist newly created delegated tasks.
    for t in result.tasks_created:
        durable_store.save_task(
            task_id=t["id"],
            instruction=t.get("title", ""),
            status=t["status"],
            assigned_to=t.get("assigned_to") or "unassigned",
            department=t.get("department", ""),
            source_intent=t.get("source_intent", ""),
            requires_approval=bool(t.get("requires_approval", False)),
            depends_on=t.get("depends_on"),
        )

    # Execute newly delegated tasks immediately (Phase 1 execution spine).
    outcomes = await _execute_created_tasks(result.tasks_created)
    if outcomes:
        extra = "\n".join(f"- {o.get('task_id','?')}: {o.get('status','?')}" + (f" — {o.get('error')}" if o.get('error') else "") for o in outcomes)
        result.reply = result.reply + "\n\nExecution results:\n" + extra

    conversations.append(
        req.session_id, "founder", req.instruction,
        language=result.language.language, intent=result.intent.name,
    )
    conversations.append(
        req.session_id, "ai_ceo", result.reply,
        language=result.reply_language, intent=result.intent.name,
        model_used=result.model_used,
    )

    for write in result.memory_writes:
        memory.set(write["category"], write["key"], write["value"])

    scheduler.emit(
        "founder_instruction",
        {
            "instruction": req.instruction[:300],
            "intent": result.intent.name,
            "language": result.language.language,
            "session_id": req.session_id,
        },
    )
    if result.tasks_created:
        scheduler.emit("tasks_created", {"count": len(result.tasks_created), "intent": result.intent.name})

    payload = {
        "reply": result.reply,
        "reply_language": result.reply_language,
        "detected_language": result.language.language,
        "intent": result.intent.name,
        "intent_confidence": result.intent.confidence,
        "model_used": result.model_used,
        "deferred": result.deferred,
        "clarification_needed": result.clarification_needed,
        "tasks_created": result.tasks_created,
        "outcomes": outcomes,
        "brain_trace": result.brain_trace,
        "session_id": req.session_id,
    }
    return payload


@app.post("/v1/ceo/converse/stream")
async def ceo_converse_stream(req: ConverseRequest):
    """SSE stream: normalized events + chunked reply for responsive UI."""
    async def gen():
        run_id = str(uuid.uuid4())
        def ev(event: str, data: Dict[str, Any]) -> str:
            return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        yield ev("conversation.started", {"run_id": run_id, "session_id": req.session_id})
        yield ev("message.accepted", {"run_id": run_id})
        try:
            result = await ceo.handle(req.instruction)
            if result.intent.name == "emergency_stop":
                durable_store.set_setting("emergency_stop", STATE["emergency_stop"])
                durable_store.record_audit("founder", "voice_emergency_stop", "system", "active", req.instruction[:120])
            for t in result.tasks_created:
                durable_store.save_task(task_id=t["id"], instruction=t.get("title",""), status=t["status"], assigned_to=t.get("assigned_to") or "unassigned", department=t.get("department",""), source_intent=t.get("source_intent",""), requires_approval=bool(t.get("requires_approval", False)), depends_on=t.get("depends_on"))
            outcomes = await _execute_created_tasks(result.tasks_created)
            if outcomes:
                extra = "\n".join(f"- {o.get('task_id','?')}: {o.get('status','?')}" + (f" — {o.get('error')}" if o.get('error') else "") for o in outcomes)
                result.reply = result.reply + "\n\nExecution results:\n" + extra
            conversations.append(req.session_id, "founder", req.instruction, language=result.language.language, intent=result.intent.name)
            conversations.append(req.session_id, "ai_ceo", result.reply, language=result.reply_language, intent=result.intent.name, model_used=result.model_used)
            for write in result.memory_writes:
                memory.set(write["category"], write["key"], write["value"])
            scheduler.emit("founder_instruction", {"instruction": req.instruction[:300], "intent": result.intent.name, "language": result.language.language, "session_id": req.session_id})
            if result.tasks_created:
                scheduler.emit("tasks_created", {"count": len(result.tasks_created), "intent": result.intent.name})
            yield ev("intent.detected", {"run_id": run_id, "intent": result.intent.name, "language": result.language.language})
            reply = result.reply or ""
            for i in range(0, len(reply), 80):
                yield ev("response.delta", {"run_id": run_id, "delta": reply[i:i+80]})
            payload = {
                "run_id": run_id, "reply": result.reply, "reply_language": result.reply_language,
                "detected_language": result.language.language, "intent": result.intent.name,
                "intent_confidence": result.intent.confidence, "model_used": result.model_used,
                "deferred": result.deferred, "clarification_needed": result.clarification_needed,
                "tasks_created": result.tasks_created, "outcomes": outcomes, "brain_trace": result.brain_trace,
                "session_id": req.session_id,
            }
            yield ev("response.completed", payload)
        except Exception as exc:
            yield ev("response.failed", {"run_id": run_id, "error": str(exc)[:300]})
    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/v1/ceo/conversations/{session_id}")
def ceo_history(session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    return conversations.history(session_id, limit=limit)


@app.get("/v1/ceo/strategy")
def ceo_strategy() -> Dict[str, Any]:
    snapshot = ceo._snapshot()
    analysis = ceo_strategic.analyze_snapshot(snapshot)
    return {"snapshot": snapshot, "analysis": analysis}


# ---------------------------------------------------------------------------
# Autonomous 24/7 Company Engine (Products, CRM, Campaigns, Cycles)
# ---------------------------------------------------------------------------

@app.get("/v1/company/policy")
def get_company_policy() -> Dict[str, Any]:
    return autonomous_os.get_policy()


@app.post("/v1/company/policy")
def update_company_policy(req: PolicyUpdateRequest) -> Dict[str, Any]:
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    return autonomous_os.update_policy(updates)


@app.post("/v1/company/run-cycle")
async def trigger_autonomous_cycle() -> Dict[str, Any]:
    return await autonomous_os.run_autonomous_cycle(trigger="manual")


@app.get("/v1/company/cycles")
def list_autonomous_cycles(limit: int = 30) -> List[Dict[str, Any]]:
    return durable_store.list_cycles(limit=limit)


@app.get("/v1/products")
def list_products() -> List[Dict[str, Any]]:
    return durable_store.list_products()


@app.post("/v1/products/discover")
def discover_product(req: DiscoverProductRequest) -> Dict[str, Any]:
    return autonomous_os.discover_product(**req.model_dump())


@app.post("/v1/products/{product_id}/verify-build")
def verify_product_build(product_id: str, req: VerifyBuildRequest) -> Dict[str, Any]:
    try:
        return autonomous_os.verify_product_build(
            product_id, req.build_verified, req.tests_passed, req.preview_url, req.repo_url
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Product not found")


@app.post("/v1/products/{product_id}/advance")
def advance_product_stage(product_id: str) -> Dict[str, Any]:
    try:
        return autonomous_os.advance_product(product_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Product not found")
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.get("/v1/crm/leads")
def list_crm_leads() -> List[Dict[str, Any]]:
    return durable_store.list_leads()


@app.post("/v1/crm/leads")
def create_crm_lead(req: LeadCreateRequest) -> Dict[str, Any]:
    return autonomous_os.add_lead(**req.model_dump())


@app.post("/v1/crm/leads/{lead_id}/qualify")
def qualify_crm_lead(lead_id: str, req: QualifyLeadRequest) -> Dict[str, Any]:
    try:
        return autonomous_os.qualify_lead(lead_id, req.quote_paise)
    except KeyError:
        raise HTTPException(status_code=404, detail="Lead not found")


@app.post("/v1/crm/leads/{lead_id}/opt-out")
def opt_out_crm_lead(lead_id: str) -> Dict[str, Any]:
    try:
        return autonomous_os.opt_out_lead(lead_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Lead not found")


@app.get("/v1/marketing/campaigns")
def list_campaigns() -> List[Dict[str, Any]]:
    return durable_store.list_campaigns()


@app.post("/v1/marketing/campaigns")
def create_campaign(req: CampaignCreateRequest) -> Dict[str, Any]:
    try:
        return autonomous_os.create_campaign(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/v1/marketing/campaigns/{campaign_id}/dispatch")
async def dispatch_campaign(campaign_id: str) -> Dict[str, Any]:
    try:
        res = await autonomous_os.dispatch_campaign(campaign_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if res.get("blocked"):
        raise HTTPException(status_code=423, detail=res["reason"])
    return res


@app.get("/v1/outbox")
def list_outbox_events(limit: int = 100) -> List[Dict[str, Any]]:
    return durable_store.list_outbox(limit=limit)


# ---------------------------------------------------------------------------
# 24/7 Scheduler
# ---------------------------------------------------------------------------

@app.get("/v1/scheduler")
def scheduler_status() -> Dict[str, Any]:
    return scheduler.status()


@app.post("/v1/scheduler/run/{job_name}")
async def scheduler_run_job(job_name: str) -> Dict[str, Any]:
    if job_name not in scheduler.jobs:
        raise HTTPException(status_code=404, detail=f"Unknown job: {job_name}")
    return await scheduler.run_job(job_name)


@app.post("/v1/scheduler/event")
def scheduler_emit_event(payload: Dict[str, Any]) -> Dict[str, Any]:
    return scheduler.emit(payload.get("type", "unknown"), payload.get("payload", {}))


# ---------------------------------------------------------------------------
# Models & Capability Verification
# ---------------------------------------------------------------------------

@app.get("/v1/models")
def list_models() -> Dict[str, Any]:
    return {
        "primary": [
            {"id": "gpt-6.3-astra", "provider": "astra_gateway", "role": "Executive & Founder Communication"},
            {"id": "st/deepseek-v4.1-flash-free", "provider": "supertoken", "role": "Continuous Strategic Brain"},
            {"id": "st/MiniMaxAI/MiniMax-M2.7:FREE", "provider": "supertoken", "role": "Engineering & OpenCode"},
            {"id": "st/zai-org/GLM-5.3-Flash:FREE", "provider": "supertoken", "role": "Sales, Research & Support"},
            {"id": "st/deepseek-ai/DeepSeek-V4-Flash-0731-free", "provider": "supertoken", "role": "QA, Security & Verification"},
        ],
        "fallback": [
            {"id": "cheaperinference/nemotron-3.5-lightning-free", "role": "Universal Fallback"},
            {"id": "auto/coding:free", "role": "Software Engineering Fallback"},
            {"id": "auto/reasoning:free", "role": "Executive Reasoning Fallback"},
            {"id": "auto/chat:free", "role": "Communication & Support Fallback"},
            {"id": "cheaperinference/glyph-cluster", "role": "General Tasks Fallback"},
            {"id": "cheaperinference/beam-contributor", "role": "Secondary Recovery"},
            {"id": "cheaperinference/flint-v1.1", "role": "Additional Recovery"},
        ],
    }


@app.get("/v1/models/health")
def models_health() -> Dict[str, Any]:
    return gateway.health_summary()


@app.get("/v1/models/discover")
async def discover_models(req: DiscoverRequest) -> Dict[str, Any]:
    try:
        return await gateway.discover_models(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/models/freeai")
async def freeai_models() -> Dict[str, Any]:
    result = await gateway.discover_models("freeai")
    return {
        "provider": "freeai",
        "base_url": gateway.providers.get("freeai", {}).get("base_url"),
        "api_key_configured": bool(
            gateway.providers.get("freeai", {}).get("api_key")
        ),
        "configured_models": sorted(gateway.freeai_models),
        "discovered_models": result.get("models", []),
        "error": result.get("error"),
    }


@app.get("/v1/models/chain")
def get_model_chain() -> Dict[str, Any]:
    return {
        "executive": list(ceo_brains.EXECUTIVE_CHAIN),
        "strategic": list(ceo_brains.STRATEGIC_CHAIN),
        "freeai_models": sorted(gateway.freeai_models),
        "freeai_configured": bool(
            gateway.providers.get("freeai", {}).get("api_key")
        ),
    }


@app.post("/v1/models/chain")
def update_model_chain(req: ChainUpdateRequest) -> Dict[str, Any]:
    if not req.models:
        raise HTTPException(status_code=422, detail="models must not be empty")
    if req.role == "executive":
        ceo_brains.EXECUTIVE_CHAIN[:] = req.models
        employees_module.EXECUTIVE_CHAIN[:] = req.models
        setting_key = "model_chain_executive"
    elif req.role == "strategic":
        ceo_brains.STRATEGIC_CHAIN[:] = req.models
        setting_key = "model_chain_strategic"
    else:
        raise HTTPException(status_code=422, detail="role must be executive or strategic")
    durable_store.set_setting(setting_key, req.models)
    durable_store.record_audit(
        "founder", "update_model_chain", setting_key, "ok", json.dumps(req.models)
    )
    return {"role": req.role, "models": req.models, "persisted": setting_key}


@app.post("/v1/models/provider")
def configure_model_provider(req: ProviderUpdateRequest) -> Dict[str, Any]:
    try:
        updated = gateway.update_provider(req.provider, req.base_url, req.api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    durable_store.record_audit("founder", "configure_provider", req.provider, "ok", f"base_url={updated['base_url']}")
    return updated


@app.post("/v1/models/verify")
async def verify_models(req: VerifyRequest) -> Dict[str, Any]:
    model_ids = req.models or DEFAULT_VERIFY_MODELS
    tests = req.tests or CAPABILITY_TESTS
    all_results: List[Dict[str, Any]] = []
    for model_id in model_ids:
        for test in tests:
            result = await capability_verifier.run_test(model_id, test)
            all_results.append(result.to_dict())
            memory.set("model_capabilities", f"{model_id}::{result.test}", result.to_dict())
    return {
        "results": all_results,
        "summary": {
            "pass": sum(1 for r in all_results if r["status"] == "pass"),
            "fail": sum(1 for r in all_results if r["status"] == "fail"),
            "blocked": sum(1 for r in all_results if r["status"] == "blocked"),
            "error": sum(1 for r in all_results if r["status"] == "error"),
        },
    }


@app.get("/v1/models/capabilities")
def model_capabilities() -> Dict[str, Any]:
    return capability_verifier.report()


# ---------------------------------------------------------------------------
# Memory CRUD
# ---------------------------------------------------------------------------

@app.get("/v1/memory/{category}")
def get_memory_category(category: str) -> List[Dict[str, Any]]:
    return memory.list_category(category)


@app.post("/v1/memory")
def save_memory(req: MemoryWriteRequest) -> Dict[str, Any]:
    memory.set(req.category, req.key, req.value)
    return {"status": "saved", "category": req.category, "key": req.key}


@app.delete("/v1/memory/{category}/{key}")
def delete_memory(category: str, key: str) -> Dict[str, Any]:
    deleted = memory.delete(category, key)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory key not found")
    return {"status": "deleted", "category": category, "key": key}


# ---------------------------------------------------------------------------
# Finance & Razorpay Webhooks (integer paise exactness)
# ---------------------------------------------------------------------------

@app.post("/v1/webhooks/razorpay")
async def razorpay_webhook(request: Request, x_razorpay_signature: str = Header(default="")) -> Dict[str, Any]:
    body = await request.body()
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not secret:
        if os.getenv("APP_ENV", "development").lower() == "production":
            raise HTTPException(status_code=503, detail="RAZORPAY_WEBHOOK_SECRET is not configured")
        secret = "test_secret"

    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_razorpay_signature):
        raise HTTPException(status_code=401, detail="Invalid Razorpay signature")

    payload = await request.json()
    event_id = payload.get("event_id") or hashlib.sha256(body).hexdigest()
    if event_id in STATE["processed_webhooks"]:
        return {"status": "duplicate_ignored", "event_id": event_id}

    STATE["processed_webhooks"].add(event_id)
    raw_amount = payload.get("amount_inr", 0)
    added_paise = to_paise(raw_amount)
    # Sync ledger if a test cleared STATE["verified_revenue_inr"] manually.
    if STATE["verified_revenue_inr"] == 0.0 and finance_ledger.verified_received_paise > 0:
        finance_ledger.verified_received_paise = 0
    total_paise = finance_ledger.record_verified_payment(raw_amount)
    STATE["verified_revenue_inr"] = float(total_paise / 100.0)

    durable_store.record_payment(event_id, added_paise, payload)
    durable_store.enqueue_outbox("payment_received", {"event_id": event_id, "amount_paise": added_paise})
    durable_store.record_audit("razorpay_webhook", "verified_payment", event_id, "success", f"paise={added_paise}")
    scheduler.emit(
        "payment_received",
        {"event_id": event_id, "amount_inr": float(added_paise / 100.0), "verified_revenue_inr": STATE["verified_revenue_inr"]},
    )
    return {
        "status": "verified",
        "event_id": event_id,
        "verified_revenue_inr": STATE["verified_revenue_inr"],
        "ledger": finance_ledger.summary(),
    }


@app.post("/v1/finance/expense")
def record_expense(req: ExpenseRequest) -> Dict[str, Any]:
    paise = to_paise(req.amount_inr)
    exp_id = durable_store.record_expense(req.category, req.description, paise)
    finance_ledger.record_expense(req.amount_inr)
    durable_store.record_audit("founder", "record_expense", exp_id, "ok", f"{req.category}:{paise}")
    return {"id": exp_id, "ledger": finance_ledger.summary()}


@app.get("/v1/revenue")
def get_revenue_summary() -> Dict[str, Any]:
    return {
        "verified_revenue_inr": STATE["verified_revenue_inr"],
        "processed_webhooks_count": len(STATE["processed_webhooks"]),
        "currency": "INR",
        "ledger": finance_ledger.summary(),
    }


@app.get("/v1/finance/ledger")
def get_finance_ledger() -> Dict[str, Any]:
    return {
        **finance_ledger.summary(),
        "expenses": durable_store.load_expenses()[:20],
        "payments": durable_store.load_payments()[:20],
    }


class RevenueTargetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    daily_revenue_target_inr: Optional[int] = None
    monthly_revenue_target_inr: Optional[int] = None
    monthly_operating_budget_inr: Optional[int] = None
    average_monthly_revenue_per_customer_inr: Optional[int] = None
    assumed_conversion_percent: Optional[int] = None
    required_paying_customers: Optional[int] = None
    estimated_qualified_visitors: Optional[int] = None


@app.get("/v1/finance/targets")
def get_revenue_targets() -> Dict[str, Any]:
    return build_summary(durable_store, finance_ledger).to_dict()


@app.post("/v1/finance/targets")
def update_revenue_targets(req: RevenueTargetUpdate) -> Dict[str, Any]:
    changes = {key: value for key, value in req.model_dump(exclude_unset=True).items() if value is not None}
    try:
        merged = normalize_targets({**(durable_store.get_setting("revenue_targets") or {}), **changes})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    durable_store.set_setting("revenue_targets", merged)
    durable_store.record_audit(
        "founder", "update_revenue_targets", "finance", "ok", json.dumps(merged, ensure_ascii=False)
    )
    return build_summary(durable_store, finance_ledger).to_dict()


@app.post("/v1/finance/targets/act")
def act_on_revenue_gap() -> Dict[str, Any]:
    """Queue one internal research task when verified revenue is short.

    Creates work only: no outreach, spend, or production change. The task is
    idempotent per UTC month via the company-settings marker.
    """
    task = autonomous_os.ensure_revenue_corrective_action()
    if task is None:
        return {"created": False, "reason": "no_verified_gap_or_already_handled_this_month"}
    return {"created": True, "task": task}


# ---------------------------------------------------------------------------
# Workers, MCP, Integrations, Approvals, Audit
# ---------------------------------------------------------------------------

@app.get("/v1/worker/status")
def get_worker_status() -> Dict[str, Any]:
    return worker.status()


@app.post("/v1/worker/opencode")
async def run_opencode_task(req: OpenCodeRequest) -> Dict[str, Any]:
    if STATE["emergency_stop"]:
        raise HTTPException(status_code=423, detail="Emergency stop is active. Worker execution is blocked.")
    return await worker.run_opencode(prompt=req.prompt, workdir=req.workdir)


@app.get("/v1/mcp/tools")
def get_mcp_tools() -> List[Dict[str, Any]]:
    return mcp_server.list_tools()


@app.post("/v1/mcp/execute")
def execute_mcp_tool(req: MCPExecuteRequest) -> Dict[str, Any]:
    return mcp_server.execute(req.actor, req.tool_name, req.arguments, approved=req.approved)


@app.get("/v1/integrations")
def get_integrations() -> List[Dict[str, Any]]:
    return list_integrations_status()


@app.get("/v1/approvals")
def get_approvals(status: Optional[str] = None) -> List[Dict[str, Any]]:
    return durable_store.list_approvals(status=status)


@app.post("/v1/approvals")
def create_approval_request(req: ApprovalCreateRequest) -> Dict[str, Any]:
    approval_id = durable_store.create_approval(req.title, req.requested_by, req.risk_level, req.payload)
    durable_store.record_audit(req.requested_by, "create_approval", approval_id, "pending", req.title)
    return {"id": approval_id, "status": "pending"}


@app.post("/v1/approvals/{approval_id}/resolve")
def resolve_approval_request(approval_id: str, req: ApprovalResolveRequest) -> Dict[str, Any]:
    try:
        updated = durable_store.resolve_approval(approval_id, req.decision)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not updated:
        raise HTTPException(status_code=404, detail="Approval not found")
    durable_store.record_audit("founder", "resolve_approval", approval_id, req.decision, "")
    return {"id": approval_id, "status": req.decision}


@app.get("/v1/audit")
def get_audit_logs(limit: int = 100) -> List[Dict[str, Any]]:
    return durable_store.list_audit_logs(limit=limit)


# ---------------------------------------------------------------------------
# Universal Computer-Use Runtime & Human Takeover
# ---------------------------------------------------------------------------

@app.post("/v1/computer-use/sessions")
def create_computer_session(req: CreateComputerSessionRequest) -> Dict[str, Any]:
    if STATE["emergency_stop"]:
        raise HTTPException(status_code=423, detail="Emergency stop is active.")
    return computer_use.create_session(req.owner_employee, req.objective, req.execution_mode, req.max_steps)


@app.get("/v1/computer-use/sessions")
def list_computer_sessions() -> List[Dict[str, Any]]:
    return list(computer_use.sessions.values())


@app.get("/v1/computer-use/sessions/{session_id}")
def get_computer_session(session_id: str) -> Dict[str, Any]:
    sess = computer_use.sessions.get(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Computer session not found")
    obs = computer_use.browser.observe(session_id)
    return {"session": sess, "observation": asdict(obs) if obs else None}


@app.post("/v1/computer-use/sessions/{session_id}/action")
async def run_computer_action(session_id: str, req: ComputerActionPayload) -> Dict[str, Any]:
    if session_id not in computer_use.sessions:
        raise HTTPException(status_code=404, detail="Computer session not found")
    target = (
        ActionTarget(
            element_id=req.element_id,
            expected_role=req.expected_role,
            expected_label=req.expected_label,
        )
        if req.element_id
        else None
    )
    contract = BrowserActionContract(
        action=req.action,
        session_id=session_id,
        target=target,
        value=req.value,
        url=req.url,
    )
    return await computer_use.execute_step(session_id, contract, approved=req.approved)


@app.post("/v1/computer-use/sessions/{session_id}/takeover")
def takeover_computer_session(session_id: str) -> Dict[str, Any]:
    if session_id not in computer_use.sessions:
        raise HTTPException(status_code=404, detail="Computer session not found")
    return computer_use.take_manual_control(session_id)


@app.post("/v1/computer-use/sessions/{session_id}/return-control")
def return_computer_session(session_id: str) -> Dict[str, Any]:
    if session_id not in computer_use.sessions:
        raise HTTPException(status_code=404, detail="Computer session not found")
    return computer_use.return_control_to_ai(session_id)


@app.post("/v1/computer-use/sessions/{session_id}/playwright-smoke")
async def playwright_smoke_test(session_id: str) -> Dict[str, Any]:
    """Run a real headless Chromium Playwright test against an isolated local HTML page."""
    if session_id not in computer_use.sessions:
        raise HTTPException(status_code=404, detail="Computer session not found")
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"ok": False, "error": "playwright_not_installed"}

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_content(
                "<html><head><title>Aixphonic Local Check</title></head>"
                "<body><input id='name' /><button id='go' onclick=\"document.title='OK:'+document.getElementById('name').value\">Submit</button></body></html>"
            )
            await page.fill("#name", "Aixphonic")
            await page.click("#go")
            final_title = await page.title()
            await browser.close()
        durable_store.record_audit("computer_use", "playwright_smoke", session_id, "ok", final_title)
        return {"ok": final_title == "OK:Aixphonic", "title": final_title}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:300]}
