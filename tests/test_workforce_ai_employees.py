"""Acceptance tests for human-like AI employees and closed-loop computer-use runners."""
import asyncio
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
sys.path.insert(0, str(ROOT / "services" / "api"))

from aixphonic.computer_use.contracts import SessionState  # noqa: E402
from aixphonic.computer_use.execution.agent_runner import ClosedLoopRunner  # noqa: E402
from aixphonic.computer_use.runtime import ComputerUseRuntime  # noqa: E402
from app.main import STATE, app  # noqa: E402

client = TestClient(app)

SAMPLE_HTML = """
<html>
  <head><title>Aixphonic Customer Portal</title></head>
  <body>
    <form>
      <input id="company_name" name="company_name" placeholder="Company Name" />
      <button id="deploy_button" role="button">Deploy</button>
    </form>
  </body>
</html>
"""


class FakeGateway:
    def __init__(self, payload: dict):
        self.payload = payload
        self.calls = 0

    async def chat_completion(self, messages, fallback_chain, max_tokens=512, **kwargs):
        self.calls += 1
        return {
            "choices": [{"message": {"content": json.dumps(self.payload)}}],
            "_gateway_model": "fake-planner-model",
        }


def test_closed_loop_agent_runner_uses_model_plan_and_verifies(tmp_path):
    rt = ComputerUseRuntime(
        db_path=str(tmp_path / "runner.db"),
        allowed_origins=["https://portal.aixphonic.test"],
        page_fetcher=lambda url: SAMPLE_HTML,
    )
    sid = rt.create_session("emp-11", "Fill customer form and deploy")["session_id"]
    plan = {
        "plan": "Fill the portal form and submit",
        "actions": [
            {"action": "browser.navigate", "url": "https://portal.aixphonic.test/form"},
            {"action": "browser.type", "element_id": "company_name", "expected_role": "textbox", "value": "Acme Robotics"},
            {"action": "browser.click", "element_id": "deploy_button", "expected_role": "button", "expected_label": "Deploy"},
        ],
        "done": True,
        "verify": "form_state",
    }
    gw = FakeGateway(plan)
    runner = ClosedLoopRunner(runtime=rt, gateway=gw, fallback_chain=["fake-model"])
    result = asyncio.run(runner.run(sid))
    assert result.status == SessionState.COMPLETED.value
    assert result.verified is True
    assert result.model_used == "fake-planner-model"
    assert gw.calls == 1
    assert len(result.steps) == 3
    assert rt.browser.sessions[sid]["form_values"]["company_name"] == "Acme Robotics"


class DeferredGateway:
    async def chat_completion(self, messages, fallback_chain, max_tokens=512, **kwargs):
        return {"deferred": True, "reason": "all_models_unavailable", "errors": []}


def test_runner_offline_deterministic_fallback_and_human_pause(tmp_path):
    rt = ComputerUseRuntime(
        db_path=str(tmp_path / "offline.db"),
        allowed_origins=["https://portal.aixphonic.test"],
        page_fetcher=lambda url: SAMPLE_HTML,
    )
    sid = rt.create_session("emp-13", "type into portal form and click deploy")["session_id"]
    runner = ClosedLoopRunner(runtime=rt, gateway=DeferredGateway(), fallback_chain=[])
    asyncio.run(rt.execute_step(sid, _nav(sid)))
    # Deterministic planner sees textbox + button and fills/clicks them
    res = asyncio.run(runner.run(sid, max_steps=4))
    assert res.status == SessionState.COMPLETED.value
    assert rt.browser.sessions[sid]["form_values"]["company_name"] == "Aixphonic"

    # Human takeover immediately pauses the closed loop
    rt2 = ComputerUseRuntime(db_path=str(tmp_path / "pause.db"), page_fetcher=lambda url: SAMPLE_HTML)
    sid2 = rt2.create_session("emp-13", "type into form")["session_id"]
    rt2.take_manual_control(sid2, reason="founder_login")
    runner2 = ClosedLoopRunner(runtime=rt2, gateway=DeferredGateway(), fallback_chain=[])
    paused = asyncio.run(runner2.run(sid2))
    assert paused.status == "paused_for_human"


def _nav(sid):
    from aixphonic.computer_use.contracts import BrowserActionContract

    return BrowserActionContract(action="browser.navigate", session_id=sid, url="https://portal.aixphonic.test/form")


def test_employee_profiles_and_human_like_chat():
    resp = client.get("/v1/employees/emp-12/profile")
    assert resp.status_code == 200
    prof = resp.json()
    assert prof["role"] == "Backend Engineer"
    assert prof["name"]

    hello = client.post("/v1/employees/emp-12/chat", json={"message": "hello"}).json()
    assert hello["employee_id"] == "emp-12"
    assert len(hello["reply"]) > 10

    role = client.post("/v1/employees/emp-19/chat", json={"message": "what is your role?"}).json()
    assert "Finance" in role["reply"] or "finance" in role["reply"]

    for i in range(1, 23):
        eid = f"emp-{i:02d}"
        p = client.get(f"/v1/employees/{eid}/profile").json()
        assert p["role"]
        assert p["greeting"]


def test_employee_chat_work_instruction_creates_real_task():
    client.post("/v1/emergency-stop", json={"active": False})
    before = len(client.get("/v1/tasks").json())
    resp = client.post("/v1/employees/emp-12/chat", json={"message": "build a health endpoint for me"}).json()
    assert resp["action_taken"] is True
    assert resp["task_id"]
    tasks = client.get("/v1/tasks").json()
    assert len(tasks) >= before + 1
    task = next(t for t in tasks if t["id"] == resp["task_id"])
    assert task["assigned_to"] == "emp-12"
    assert task["status"] in ("completed", "deferred", "queued")


def test_workspace_scoped_file_and_terminal_api():
    w = client.post("/v1/workspace/file", json={"path": "notes/hello.txt", "content": "Aixphonic"}).json()
    assert w["ok"] is True
    r = client.get("/v1/workspace/file", params={"path": "notes/hello.txt"}).json()
    assert r["content"] == "Aixphonic"
    traversal = client.post("/v1/workspace/file", json={"path": "../../evil.txt", "content": "x"}).json()
    assert traversal.get("blocked") is True

    files = client.get("/v1/workspace/files").json()
    assert any(f["path"] == "notes/hello.txt" for f in files)

    t = client.post("/v1/workspace/terminal", json={"argv": ["python", "--version"]}).json()
    assert t["ok"] is True
    blocked = client.post("/v1/workspace/terminal", json={"argv": ["curl", "http://evil.test"]}).json()
    assert blocked.get("blocked") is True


def test_real_playwright_live_browser_type_click_changes_dom():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    pytest = __import__("pytest")
    try:
        import playwright  # noqa: F401
    except Exception:
        pytest.skip("playwright not installed")

    html = (
        b"<html><head><title>Live Test</title></head><body>"
        b"<input id='name' name='name' placeholder='Name' />"
        b"<button id='go' onclick=\"document.title='OK:'+document.getElementById('name').value\">Submit</button>"
        b"</body></html>"
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(html)

        def log_message(self, *args):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rt = ComputerUseRuntime(
            db_path="storage/pytest_pw.db",
            allowed_origins=[f"http://127.0.0.1:{port}"],
            allow_localhost_test=True,
        )
        sid = rt.create_session("emp-11", "live browser test")["session_id"]

        from aixphonic.computer_use.contracts import ActionTarget, BrowserActionContract

        async def run():
            r1 = await rt.execute_step(sid, BrowserActionContract(action="browser.navigate", session_id=sid, url=f"http://127.0.0.1:{port}/"))
            r2 = await rt.execute_step(sid, BrowserActionContract(action="browser.type", session_id=sid, target=ActionTarget(element_id="name", expected_role="textbox"), value="Aixphonic"))
            r3 = await rt.execute_step(sid, BrowserActionContract(action="browser.click", session_id=sid, target=ActionTarget(element_id="go", expected_role="button", expected_label="Submit")))
            return r1, r2, r3

        r1, r2, r3 = asyncio.run(run())
        assert r1["ok"] and r2["ok"] and r3["ok"]
        assert r2.get("live") is True and r3.get("live") is True
        obs = rt.browser.observe(sid)
        assert obs is not None and obs.title == "OK:Aixphonic"
    finally:
        srv.shutdown()
