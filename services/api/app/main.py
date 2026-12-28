import hashlib
import hmac
import os
import sys
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "worker"))
from instabox_worker import InstaBoxWorker  # noqa: E402

from .capabilities.verifier import CapabilityVerifier
from .ceo.brains import BrainCoordinator, CommunicationBrain, ExecutionBrain, StrategicBrain, build_snapshot
from .ceo.conversation import ConversationStore
from .employees import EMPLOYEES, EXECUTIVE_CHAIN
from .gateway import ModelGateway
from .memory import ExecutiveMemory
from .scheduler import CompanyJobs, EventSubscribers, SchedulerEngine, register_all

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Start/stop the 24/7 scheduler with the API process.

    The scheduler reference resolves at startup time (after module load),
    so it can be declared here before the engine is constructed below.
    """
    if os.getenv("SCHEDULER_ENABLED", "true").lower() != "false":
        await scheduler.start()
    yield
    await scheduler.stop()


app = FastAPI(title="Aixphonic AI Company OS", version="0.4.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
gateway = ModelGateway()
worker = InstaBoxWorker()
DB_PATH = str(Path(__file__).resolve().parents[3] / "aixphonic_memory.db")
memory = ExecutiveMemory(DB_PATH)
conversations = ConversationStore(DB_PATH)
DASHBOARD_HTML = Path(__file__).resolve().parents[3] / "apps" / "dashboard" / "index.html"

STATE: Dict[str, Any] = {
    "emergency_stop": False,
    "tasks": [],
    "processed_webhooks": set(),
    "verified_revenue_inr": 0.0,
    "employees": EMPLOYEES,
    "product_count": 0,
    "lead_count": 0,
}

# Three-brain executive architecture (spec Section 3).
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

# 24/7 event-driven scheduler (spec Sections 12/21) — deterministic jobs,
# event subscribers, and one gated strategic-review job that only calls a
# model when the company snapshot materially changed.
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

# Model capability verification engine (spec Section 9).
capability_verifier = CapabilityVerifier(gateway=gateway, memory=memory)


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


@app.get("/", response_class=HTMLResponse)
def root_dashboard() -> HTMLResponse:
    if DASHBOARD_HTML.exists():
        return HTMLResponse(content=DASHBOARD_HTML.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Aixphonic AI Company OS</h1><p>API is running. Visit <a href='/docs'>/docs</a>.</p>")


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "company": "Aixphonic",
        "emergency_stop": STATE["emergency_stop"],
        "employees_count": len(EMPLOYEES),
    }


@app.get("/v1/employees")
def list_employees() -> List[Dict[str, Any]]:
    return [asdict(emp) for emp in EMPLOYEES]


@app.get("/v1/tasks")
def list_tasks() -> List[Dict[str, Any]]:
    return STATE["tasks"]


@app.post("/v1/emergency-stop")
def set_emergency_stop(req: EmergencyStopRequest) -> Dict[str, Any]:
    STATE["emergency_stop"] = req.active
    return {"emergency_stop": STATE["emergency_stop"]}


@app.post("/v1/executive/command")
async def executive_command(req: CommandRequest) -> Dict[str, Any]:
    if STATE["emergency_stop"]:
        raise HTTPException(status_code=423, detail="Emergency stop is active. New execution is blocked.")

    task_id = str(uuid.uuid4())
    task = {
        "id": task_id,
        "instruction": req.instruction,
        "status": "queued",
        "assigned_to": "emp-01",
    }
    STATE["tasks"].append(task)

    result = await gateway.chat_completion(
        messages=[
            {"role": "system", "content": "You are the AI Executive of Aixphonic. Plan concisely."},
            {"role": "user", "content": req.instruction},
        ],
        fallback_chain=EXECUTIVE_CHAIN,
    )
    if result.get("deferred"):
        task["status"] = "deferred"
        scheduler.emit("task_failed", {"task_id": task_id, "reason": "all_models_unavailable"})
    else:
        task["status"] = "completed"
        task["model_used"] = result.get("_gateway_model")
        scheduler.emit("task_completed", {"task_id": task_id, "model_used": task["model_used"]})
    return {"task": task, "result": result}


@app.post("/v1/ceo/converse")
async def ceo_converse(req: ConverseRequest) -> Dict[str, Any]:
    """Founder conversation through the three-brain AI CEO architecture.

    Understands natural Tamil/English/mixed instructions, creates real tasks
    via the Execution Brain, and replies in the founder's language.
    """
    result = await ceo.handle(req.instruction)

    # Persist both sides of the exchange (spec Section 2: persistent memory).
    conversations.append(
        req.session_id, "founder", req.instruction,
        language=result.language.language, intent=result.intent.name,
    )
    conversations.append(
        req.session_id, "ai_ceo", result.reply,
        language=result.reply_language, intent=result.intent.name,
        model_used=result.model_used,
    )

    # Apply approved preference writes to persistent founder memory.
    for write in result.memory_writes:
        memory.set(write["category"], write["key"], write["value"])

    # Event-driven reaction: log the instruction for the scheduler subscribers.
    scheduler.emit(
        "founder_instruction",
        {"instruction": req.instruction[:300], "intent": result.intent.name,
         "language": result.language.language, "session_id": req.session_id},
    )
    if result.tasks_created:
        scheduler.emit(
            "tasks_created",
            {"count": len(result.tasks_created), "intent": result.intent.name},
        )

    return {
        "reply": result.reply,
        "reply_language": result.reply_language,
        "detected_language": result.language.language,
        "intent": result.intent.name,
        "intent_confidence": result.intent.confidence,
        "model_used": result.model_used,
        "deferred": result.deferred,
        "clarification_needed": result.clarification_needed,
        "tasks_created": result.tasks_created,
        "brain_trace": result.brain_trace,
        "session_id": req.session_id,
    }


@app.get("/v1/ceo/conversations/{session_id}")
def ceo_history(session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    return conversations.history(session_id, limit=limit)


@app.get("/v1/ceo/strategy")
def ceo_strategy() -> Dict[str, Any]:
    """Deterministic strategic analysis of the current verified company state."""
    snapshot = ceo._snapshot()
    analysis = ceo_strategic.analyze_snapshot(snapshot)
    return {"snapshot": snapshot, "analysis": analysis}


# ---------------------------------------------------------------------------
# 24/7 scheduler (spec Sections 12/21)
# ---------------------------------------------------------------------------

@app.get("/v1/scheduler")
def scheduler_status() -> Dict[str, Any]:
    return scheduler.status()


@app.post("/v1/scheduler/run/{job_name}")
async def scheduler_run_job(job_name: str) -> Dict[str, Any]:
    """Manually trigger one job (founder dashboard / tests)."""
    if job_name not in scheduler.jobs:
        raise HTTPException(status_code=404, detail=f"Unknown job: {job_name}")
    return await scheduler.run_job(job_name)


@app.post("/v1/scheduler/event")
def scheduler_emit_event(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Inject a meaningful event (e.g. task_failed) into the reactive pipeline."""
    event_type = payload.get("type", "unknown")
    return scheduler.emit(event_type, payload.get("payload", {}))


# ---------------------------------------------------------------------------
# Model capability verification (spec Section 9)
# ---------------------------------------------------------------------------

class VerifyRequest(BaseModel):
    models: Optional[List[str]] = None
    tests: Optional[List[str]] = None


DEFAULT_VERIFY_MODELS = [
    "gpt-6.3-astra",
    "st/deepseek-v4.1-flash-free",
    "st/MiniMaxAI/MiniMax-M2.7:FREE",
    "st/zai-org/GLM-5.3-Flash:FREE",
    "st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
    "cheaperinference/nemotron-3.5-lightning-free",
]


@app.post("/v1/models/verify")
async def verify_models(req: VerifyRequest) -> Dict[str, Any]:
    """Run the capability battery. Blocked endpoints report honestly as
    'blocked: missing_api_key' — never as a fabricated pass."""
    from .capabilities.verifier import CAPABILITY_TESTS

    model_ids = req.models or DEFAULT_VERIFY_MODELS
    tests = req.tests or CAPABILITY_TESTS
    all_results: List[Dict[str, Any]] = []
    for model_id in model_ids:
        for test in tests:
            result = await capability_verifier.run_test(model_id, test)
            all_results.append(result.to_dict())
            memory.set(
                "model_capabilities",
                f"{model_id}::{result.test}",
                result.to_dict(),
            )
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
    """Advertised vs verified capability report from stored test results."""
    return capability_verifier.report()


@app.post("/v1/webhooks/razorpay")
async def razorpay_webhook(request: Request, x_razorpay_signature: str = Header(default="")) -> Dict[str, Any]:
    body = await request.body()
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "test_secret")
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_razorpay_signature):
        raise HTTPException(status_code=401, detail="Invalid Razorpay signature")

    payload = await request.json()
    event_id = payload.get("event_id") or hashlib.sha256(body).hexdigest()
    if event_id in STATE["processed_webhooks"]:
        return {"status": "duplicate_ignored", "event_id": event_id}

    STATE["processed_webhooks"].add(event_id)
    amount = float(payload.get("amount_inr", 0.0))
    STATE["verified_revenue_inr"] += amount
    scheduler.emit(
        "payment_received",
        {"event_id": event_id, "amount_inr": amount, "verified_revenue_inr": STATE["verified_revenue_inr"]},
    )
    return {"status": "verified", "event_id": event_id, "verified_revenue_inr": STATE["verified_revenue_inr"]}


@app.post("/v1/worker/opencode")
async def run_opencode_task(req: OpenCodeRequest) -> Dict[str, Any]:
    if STATE["emergency_stop"]:
        raise HTTPException(status_code=423, detail="Emergency stop is active. Worker execution is blocked.")
    return await worker.run_opencode(prompt=req.prompt, workdir=req.workdir)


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


@app.get("/v1/memory/{category}")
def get_memory_category(category: str) -> List[Dict[str, Any]]:
    return memory.list_category(category)


@app.post("/v1/memory")
def save_memory(req: MemoryWriteRequest) -> Dict[str, Any]:
    memory.set(req.category, req.key, req.value)
    return {"status": "saved", "category": req.category, "key": req.key}


@app.get("/v1/revenue")
def get_revenue_summary() -> Dict[str, Any]:
    return {
        "verified_revenue_inr": STATE["verified_revenue_inr"],
        "processed_webhooks_count": len(STATE["processed_webhooks"]),
        "currency": "INR",
    }
