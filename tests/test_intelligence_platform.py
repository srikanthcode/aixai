"""Tests for the unified intelligence platform foundation."""
from __future__ import annotations

import asyncio
import platform
from pathlib import Path

import pytest

from aixphonic.computer_use.desktop.windows_uia import WindowsUIAdapter
from aixphonic.computer_use.security.autonomy import AutonomyEnforcer, AutonomyPolicy
from aixphonic.intelligence.capability_registry import CapabilityRegistry
from aixphonic.intelligence.objective_engine import ObjectiveEngine
from aixphonic.learning.demonstrations import DemonstrationRecorder, DemoEvent
from aixphonic.learning.skill_registry import ExperienceLearningEngine, SkillRegistry
from aixphonic.memory.layers import LayeredMemory
from aixphonic.runtime.execution_router import ExecutionMode, ExecutionRouter
from aixphonic.runtime.worker_manager import ResourceAwareWorkerManager, WorkerSlot
from aixphonic.security.credential_broker import CredentialBroker
from aixphonic.tools.unified_registry import ToolSpec, UnifiedToolRegistry

ROOT = Path(__file__).resolve().parents[1]


def test_capability_registry_loads_and_validates():
    reg = CapabilityRegistry(ROOT / "configs" / "capabilities" / "capability_registry.yaml")
    assert len(reg.capabilities) >= 12
    assert reg.get("browser_semantic_control")["implementation_status"] == "implemented"
    assert reg.find_adapter("visual_desktop_control", prefer_verified=True) == "desktop_driver"


def test_unified_tool_registry_enforces_permissions_risk_and_validation():
    audited = []
    enforcer = AutonomyEnforcer(AutonomyPolicy(level="auto"), emergency_stop_fn=lambda: False)
    reg = UnifiedToolRegistry(enforcer=enforcer, audit_fn=lambda **kw: audited.append(kw))
    reg.register(ToolSpec(
        name="demo.echo", category="test", description="echo",
        input_schema={"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        output_schema={"type": "object"}, required_permissions=("demo.run",),
        risk="low", resource_scope="test", timeout_seconds=5,
        verification_rules=("non_empty",), handler=lambda a: {"echo": a["text"]},
    ))
    blocked = asyncio.run(reg.execute("employee", "demo.echo", {"text": "hi"}, permissions=()))
    assert blocked["ok"] is False and blocked["reason"].startswith("missing_permissions")
    needs_approval = asyncio.run(reg.execute("employee", "demo.echo", {"text": "hi"}, permissions=("demo.run",)))
    assert needs_approval["ok"] is False and needs_approval["requires_approval"] is True
    invalid = asyncio.run(reg.execute("employee", "demo.echo", {"text": 5}, permissions=("demo.run",), approved=True))
    assert invalid["ok"] is False and "invalid_type" in invalid["error"]
    ok = asyncio.run(reg.execute("employee", "demo.echo", {"text": "hi"}, permissions=("demo.run",), approved=True))
    assert ok["ok"] is True and ok["verified"] is True and ok["result"]["echo"] == "hi"
    missing = asyncio.run(reg.execute("employee", "demo.echo", {}, permissions=("demo.run",), approved=True))
    assert missing["ok"] is False and "missing_required_argument" in missing["error"]
    assert audited


def test_credential_broker_encrypts_scopes_and_revokes(tmp_path):
    broker = CredentialBroker(str(tmp_path / "cred.db"), master_secret="test-master-key")
    broker.put("gh_token", "github", "repo.read,repo.write", "ghp_supersecret123")
    assert broker.get("gh_token", requester="worker", authorized_scope="repo.read") == "ghp_supersecret123"
    assert broker.get("gh_token", requester="worker", authorized_scope="billing") is None
    listed = broker.list_metadata()
    assert listed and "ghp_supersecret123" not in str(listed)
    assert broker.revoke("gh_token")["revoked"] is True
    assert broker.get("gh_token", requester="founder", authorized_scope="repo.read") is None
    assert CredentialBroker.assert_no_secret_leak("clean log", ["ghp_supersecret123"]) is True
    assert CredentialBroker.assert_no_secret_leak("leaked ghp_supersecret123", ["ghp_supersecret123"]) is False


def test_execution_router_prefers_structured_and_gates_vision():
    router = ExecutionRouter([
        ExecutionMode("semantic_browser", 4, capability=lambda c: bool(c.get("url"))),
        ExecutionMode("visual_desktop", 7, requires_vision=True, capability=lambda c: bool(c.get("screenshot"))),
        ExecutionMode("official_api", 1, capability=lambda c: bool(c.get("api_endpoint"))),
    ])
    assert router.select({"api_endpoint": "x", "url": "u"})["selected"] == "official_api"
    assert router.select({"url": "u"})["selected"] == "semantic_browser"
    assert router.select({"screenshot": True}, vision_verified=False)["selected"] == "human_assisted"
    assert router.select({"screenshot": True}, vision_verified=True)["selected"] == "visual_desktop"
    assert router.select({"url": "u"}, emergency_stop=True)["selected"] is None
    assert router.select({"url": "u"}, human_control_active=True)["selected"] == "human_assisted"


def test_worker_manager_limits_heavy_slots_and_releases():
    mgr = ResourceAwareWorkerManager(
        slots=[WorkerSlot("local", "local_worker", max_heavy=1, min_free_ram_mb=512)],
        resource_probe=lambda: {"available_ram_mb": 4096, "disk_free_mb": 5000, "os": "test"},
    )
    first = mgr.reserve("t1", ram_mb=1024)
    assert first["ok"] is True
    second = mgr.reserve("t2", ram_mb=1024)
    assert second["ok"] is False and second["reason"] == "heavy_slot_capacity_reached"
    assert mgr.release("t1") is True
    assert mgr.reserve("t2", ram_mb=1024)["ok"] is True
    low = ResourceAwareWorkerManager(
        slots=[WorkerSlot("local", "local_worker", max_heavy=2, min_free_ram_mb=1024)],
        resource_probe=lambda: {"available_ram_mb": 900, "disk_free_mb": 5000},
    )
    assert low.reserve("t3", ram_mb=1024)["reason"] == "insufficient_free_ram"


def test_layered_memory_provenance_scope_secret_guard_and_retention(tmp_path):
    mem = LayeredMemory(str(tmp_path / "mem.db"), retention_seconds=0)
    written = mem.write("founder", "tone", {"style": "direct"}, provenance="founder_chat", confidence=0.9, access_scope="founder")
    assert written["ok"] is True
    assert mem.get("founder", "tone", actor="employee") is None
    assert mem.get("founder", "tone", actor="founder")["provenance"] == "founder_chat"
    with pytest.raises(ValueError):
        mem.write("company", "bad", {"api_key": "sk-123"}, provenance="x")
    mem.write("company", "pricing", {"currency": "INR"}, provenance="ledger", access_scope="company")
    assert mem.search("currency INR", actor="employee")
    assert mem.delete("company", "pricing")["ok"] is True
    assert mem.get("company", "pricing") is None


def test_skill_lifecycle_approval_rollback_and_experience_learning(tmp_path):
    reg = SkillRegistry(str(tmp_path / "skills.db"))
    mem = LayeredMemory(str(tmp_path / "mem.db"))
    learner = ExperienceLearningEngine(reg, mem)
    proposed = reg.propose({
        "name": "create_repo", "version": "1.0.0", "description": "Create an approved repo",
        "execution_steps": [{"action": "browser.navigate"}, {"action": "browser.click"}],
    })
    sid = proposed["skill_id"]
    assert reg.approve(sid)["ok"] is False
    assert reg.record_test(sid, True, "dry run passed")["test_status"] == "passed"
    assert reg.approve(sid)["ok"] is True
    assert reg.get_active("create_repo")["version"] == "1.0.0"
    v2 = reg.propose({"name": "create_repo", "version": "2.0.0", "description": "v2", "execution_steps": [{"action": "browser.navigate"}]})
    reg.record_test(v2["skill_id"], True)
    assert reg.approve(v2["skill_id"], activate_previous=True)["ok"] is True
    assert reg.get_active("create_repo")["version"] == "2.0.0"
    assert reg.rollback("create_repo", "1.0.0")["ok"] is True
    assert reg.get_active("create_repo")["version"] == "1.0.0"
    assert reg.retire(v2["skill_id"])["ok"] is True
    outcome = learner.review_completed_task(
        {"id": "task-1", "department": "Engineering", "source_intent": "repo setup"},
        [{"actions": [{"action": "browser.navigate", "result": {"ok": True}}]}],
    )
    assert outcome["proposed_skill"]["approval_status"] == "pending"


def test_demonstration_recorder_bounded_redacted_and_compiles_to_skill():
    rec = DemonstrationRecorder(max_events=3)
    demo = rec.start()
    assert rec.record(demo, DemoEvent(kind="password", text="hunter2"))["ok"] is False
    assert rec.record(demo, DemoEvent(kind="click", target="New Repo"))["ok"] is True
    assert rec.record(demo, DemoEvent(kind="type", target="Description", text="hello token=ghp_secret", url="https://github.com"))["ok"] is True
    assert rec.record(demo, DemoEvent(kind="click", target="Create"))["ok"] is True
    assert rec.record(demo, DemoEvent(kind="click", target="Overflow"))["reason"] == "event_budget_exceeded"
    compiled = rec.compile_skill(demo, "Create Repo")
    assert compiled["ok"] is True
    assert "input_description" in compiled["variables"]
    assert "ghp_secret" not in str(compiled)


def test_objective_engine_decomposes_dependencies_and_bounds_replans(tmp_path):
    eng = ObjectiveEngine(str(tmp_path / "obj.db"))
    oid = eng.create_objective("Build site\nRun tests\nDeploy approved", assigned_employee="emp-12")
    tasks = eng.list_tasks(oid)
    assert len(tasks) == 3
    assert eng.next_ready_task(oid)["id"] == tasks[0]["id"]
    eng.set_status(tasks[0]["id"], "completed")
    assert eng.next_ready_task(oid)["id"] == tasks[1]["id"]
    results = [eng.request_replan(oid, "step failed") for _ in range(4)]
    assert [r["ok"] for r in results] == [True, True, True, False]
    assert results[-1]["reason"] == "replan_budget_exhausted"
    assert eng.complete_objective(oid, verified=False)["status"] == "failed"


@pytest.mark.skipif(platform.system() != "Windows", reason="Windows UI Automation only")
def test_windows_uia_list_windows_returns_real_desktop_data():
    res = WindowsUIAdapter().list_windows()
    assert res["ok"] is True and isinstance(res["windows"], list)


def test_intelligence_api_routes_end_to_end():
    from fastapi.testclient import TestClient
    from services.api.app.main import app
    client = TestClient(app)
    caps = client.get("/v1/capabilities")
    assert caps.status_code == 200 and caps.json()["summary"]["total"] >= 12
    adapters = client.get("/v1/upstream-adapters")
    assert adapters.status_code == 200 and len(adapters.json()) == 10
    tools = client.get("/v1/tools").json()
    assert any(t["name"] == "workspace.read_file" for t in tools)
    denied = client.post("/v1/tools/execute", json={"actor": "employee", "tool": "workspace.read_file", "arguments": {"path": "x"}, "permissions": []}).json()
    assert denied["ok"] is False
    obj = client.post("/v1/objectives", json={"instruction": "Research market\nDraft plan", "assigned_employee": "emp-03"}).json()
    assert len(obj["task_ids"]) == 2
    listed = client.get(f"/v1/objectives/{obj['objective_id']}/tasks").json()
    assert len(listed) == 2 and listed[0]["assigned_employee"] == "emp-03"
    mode = client.post("/v1/execution/mode", json={"context": {"screenshot": True}, "vision_verified": False}).json()
    assert mode["selected"] == "human_assisted"
    workers = client.get("/v1/workers/status").json()
    assert workers["resources"]["cpu_count"] >= 1
    demo = client.post("/v1/demonstrations", json={"title": "t"}).json()["demo_id"]
    assert client.post(f"/v1/demonstrations/{demo}/events", json={"kind": "click", "target": "Go"}).json()["ok"] is True
    compiled = client.post(f"/v1/demonstrations/{demo}/compile", json={"name": "go_flow"}).json()
    assert compiled["ok"] is True and compiled["skill"]["approval_status"] == "pending"
