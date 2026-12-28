"""Closed-Loop Computer-Use Execution Algorithm & Persistent Runtime."""
import json
import sqlite3
import uuid
from typing import Any, Callable, Dict, List, Optional

from aixphonic.computer_use.browser.playwright_driver import IsolatedBrowserDriver
from aixphonic.computer_use.contracts import ActionTarget, BrowserActionContract, SessionState
from aixphonic.computer_use.human_control.takeover_manager import HumanTakeoverManager
from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker


class ComputerUseRuntime:
    """Unified Computer-Use Runtime connecting Browser, Terminal, Human Takeover, and Verification."""

    def __init__(
        self,
        db_path: str = "aixphonic_memory.db",
        emergency_stop_fn: Callable[[], bool] = lambda: False,
        allowed_origins: Optional[List[str]] = None,
        allow_localhost_test: bool = False,
        page_fetcher: Optional[Callable[[str], str]] = None,
    ):
        self.db_path = db_path
        self.emergency_stop_fn = emergency_stop_fn
        self.broker = ComputerUsePermissionBroker(allowed_origins=allowed_origins, allow_localhost_test=allow_localhost_test)
        self.browser = IsolatedBrowserDriver(broker=self.broker, page_fetcher=page_fetcher)
        self.takeover = HumanTakeoverManager()
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self._init_db()
        self._hydrate_sessions()

    def _hydrate_sessions(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT session_id, owner_employee, objective, state, execution_mode, steps_executed, max_steps FROM computer_sessions"
            ).fetchall()
        for r in rows:
            sid = r[0]
            self.browser.open_session(sid, r[1])
            self.sessions[sid] = {
                "session_id": sid,
                "owner_employee": r[1],
                "objective": r[2],
                "state": r[3],
                "execution_mode": r[4],
                "ai_lease_active": r[3] == SessionState.AI_CONTROLLED.value,
                "requires_fresh_observation": True,
                "steps_executed": r[5],
                "max_steps": r[6],
                "history": [],
            }

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS computer_sessions (
                    session_id TEXT PRIMARY KEY,
                    owner_employee TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    state TEXT NOT NULL,
                    execution_mode TEXT NOT NULL,
                    steps_executed INTEGER DEFAULT 0,
                    max_steps INTEGER DEFAULT 20,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS computer_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    result TEXT NOT NULL,
                    verified INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def create_session(
        self,
        owner_employee: str,
        objective: str,
        execution_mode: str = "semantic_browser",
        max_steps: int = 20,
    ) -> Dict[str, Any]:
        session_id = f"cu_{uuid.uuid4().hex[:10]}"
        self.browser.open_session(session_id, owner_employee)
        sess = {
            "session_id": session_id,
            "owner_employee": owner_employee,
            "objective": objective,
            "state": SessionState.AI_CONTROLLED.value,
            "execution_mode": execution_mode,
            "ai_lease_active": True,
            "requires_fresh_observation": True,
            "steps_executed": 0,
            "max_steps": max_steps,
            "history": [],
        }
        self.sessions[session_id] = sess
        self._persist_session(sess)
        return sess

    def _persist_session(self, sess: Dict[str, Any]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO computer_sessions (session_id, owner_employee, objective, state, execution_mode, steps_executed, max_steps)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    state = excluded.state,
                    steps_executed = excluded.steps_executed,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    sess["session_id"],
                    sess["owner_employee"],
                    sess["objective"],
                    sess["state"],
                    sess["execution_mode"],
                    sess["steps_executed"],
                    sess["max_steps"],
                ),
            )

    def _record_action(self, session_id: str, action_type: str, payload: Dict[str, Any], result: Dict[str, Any], verified: bool) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO computer_actions (session_id, action_type, payload, result, verified) VALUES (?, ?, ?, ?, ?)",
                (session_id, action_type, json.dumps(payload), json.dumps(result), int(verified)),
            )

    def take_manual_control(self, session_id: str, reason: str = "founder_takeover") -> Dict[str, Any]:
        sess = self.sessions[session_id]
        self.takeover.take_control(sess, reason=reason)
        self._persist_session(sess)
        return sess

    def return_control_to_ai(self, session_id: str, notes: str = "") -> Dict[str, Any]:
        sess = self.sessions[session_id]
        self.takeover.return_control(sess, notes=notes)
        self._persist_session(sess)
        return sess

    async def execute_step(self, session_id: str, contract: BrowserActionContract, approved: bool = False) -> Dict[str, Any]:
        sess = self.sessions.get(session_id)
        if not sess:
            return {"ok": False, "error": "session_not_found"}
        if not self.takeover.can_ai_act(sess):
            return {"ok": False, "paused": True, "reason": f"session_state_{sess['state']}"}
        if sess["steps_executed"] >= sess["max_steps"]:
            sess["state"] = SessionState.FAILED.value
            self._persist_session(sess)
            return {"ok": False, "error": "execution_budget_exceeded"}

        auth = self.broker.authorize_action(contract.action, self.emergency_stop_fn(), approved=approved)
        if auth["requires_approval"]:
            sess["state"] = SessionState.WAITING_FOR_APPROVAL.value
            self._persist_session(sess)
            return {"ok": False, "requires_approval": True, "reason": auth["reason"]}
        if not auth["allowed"]:
            return {"ok": False, "blocked": True, "reason": auth["reason"]}

        result = await self.browser.execute_action(contract)
        sess["steps_executed"] += 1
        sess["requires_fresh_observation"] = False
        sess["history"].append({"action": contract.action, "result": result})
        self._persist_session(sess)
        self._record_action(session_id, contract.action, {"url": contract.url, "value": contract.value}, result, bool(result.get("ok")))
        return result

    async def run_closed_loop(self, session_id: str, steps: List[BrowserActionContract], verify_fn: Callable[[Dict[str, Any]], bool]) -> Dict[str, Any]:
        """Bounded closed-loop execution: Observe -> Authorize -> Execute -> Verify -> Checkpoint."""
        sess = self.sessions[session_id]
        for step in steps:
            if self.emergency_stop_fn():
                return {"status": "halted_emergency_stop", "steps_executed": sess["steps_executed"]}
            if not self.takeover.can_ai_act(sess):
                return {"status": "paused_for_human", "state": sess["state"]}
            if sess["requires_fresh_observation"]:
                self.browser.observe(session_id)
            res = await self.execute_step(session_id, step)
            if not res.get("ok"):
                return {"status": "stopped_on_step", "detail": res, "steps_executed": sess["steps_executed"]}

        verified = verify_fn(self.browser.sessions[session_id])
        sess["state"] = SessionState.COMPLETED.value if verified else SessionState.RECOVERING.value
        self._persist_session(sess)
        return {"status": sess["state"], "verified": verified, "steps_executed": sess["steps_executed"]}
