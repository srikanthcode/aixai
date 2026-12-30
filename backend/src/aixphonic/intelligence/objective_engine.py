"""Objective decomposition with bounded replans and dependency-aware tasks."""
from __future__ import annotations

import sqlite3
import time
import uuid
from typing import Any, Dict, List, Optional


class ObjectiveEngine:
    def __init__(self, db_path: str = "aixphonic_memory.db", max_replans: int = 3, audit_fn=None):
        self.db_path = db_path
        self.max_replans = max_replans
        self.audit_fn = audit_fn
        self._init()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _cols(self, c, table):
        return {r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()}

    def _init(self) -> None:
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS objectives (
                    id TEXT PRIMARY KEY, instruction TEXT, status TEXT, assigned_employee TEXT,
                    replans INTEGER DEFAULT 0, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS objective_tasks (
                    id TEXT PRIMARY KEY, objective_id TEXT, idx INTEGER, title TEXT, status TEXT,
                    assigned_employee TEXT, depends_on TEXT
                );
            """)
            for col, ddl in [("assigned_employee","TEXT"),("replans","INTEGER DEFAULT 0")]:
                if col not in self._cols(c,'objectives'): c.execute(f"ALTER TABLE objectives ADD COLUMN {col} {ddl}")
            for col, ddl in [("assigned_employee","TEXT"),("depends_on","TEXT"),("idx","INTEGER"),("title","TEXT")]:
                if col not in self._cols(c,'objective_tasks'): c.execute(f"ALTER TABLE objective_tasks ADD COLUMN {col} {ddl}")

    def create_objective(self, instruction: str, success_criteria=None, assigned_employee: str = "emp-01") -> str:
        oid = f"obj_{uuid.uuid4().hex[:10]}"
        lines = [l.strip("- ").strip() for l in (instruction or "").splitlines() if l.strip()] or [instruction.strip() or "Execute objective"]
        now = time.time()
        with self._conn() as c:
            oc = self._cols(c, 'objectives')
            row = {"id": oid, "instruction": instruction, "interpretation": instruction, "success_criteria": "[]", "status": "active", "assigned_employee": assigned_employee, "replans": 0, "max_replans": self.max_replans, "created_at": now, "updated_at": now}
            row = {k:v for k,v in row.items() if k in oc}
            cols = ",".join(row.keys()); ph = ",".join(["?"]*len(row))
            c.execute(f"INSERT INTO objectives ({cols}) VALUES ({ph})", list(row.values()))
            tc = self._cols(c, 'objective_tasks')
            prev = None
            for i, line in enumerate(lines):
                tid = f"tsk_{uuid.uuid4().hex[:10]}"
                tr = {"id": tid, "objective_id": oid, "idx": i, "title": line[:200], "objective": line[:200], "status": "pending", "assigned_employee": assigned_employee, "depends_on": prev, "level": "individual_task", "priority": 5, "dependencies": "[]", "required_capabilities": "[]", "deliverables": "[]", "success_criteria": "[]", "budget_usd": 0.0, "permission_scope": "{}", "recovery_policy": "{}", "verification_method": "", "created_at": now, "updated_at": now}
                tr = {k:v for k,v in tr.items() if k in tc}
                tcols = ",".join(tr.keys()); tph = ",".join(["?"]*len(tr))
                c.execute(f"INSERT INTO objective_tasks ({tcols}) VALUES ({tph})", list(tr.values()))
                prev = tid
        return oid

    def list_tasks(self, objective_id: str) -> List[Dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM objective_tasks WHERE objective_id=? ORDER BY rowid", (objective_id,)).fetchall()
            cols = [d[1] for d in c.execute("PRAGMA table_info(objective_tasks)").fetchall()]
        out = []
        for row in rows:
            d = dict(zip(cols, row))
            d.setdefault("title", d.get("objective"))
            out.append(d)
        return out

    def next_ready_task(self, objective_id: str) -> Optional[Dict[str, Any]]:
        tasks = self.list_tasks(objective_id)
        done = {t.get("id") for t in tasks if t.get("status") == "completed"}
        for t in tasks:
            if t.get("status") == "pending" and (t.get("depends_on") is None or t.get("depends_on") in done):
                return t
        return None

    def set_status(self, task_id: str, status: str) -> None:
        with self._conn() as c:
            c.execute("UPDATE objective_tasks SET status=? WHERE id=?", (status, task_id))

    def request_replan(self, objective_id: str, reason: str = "") -> Dict[str, Any]:
        with self._conn() as c:
            row = c.execute("SELECT replans FROM objectives WHERE id=?", (objective_id,)).fetchone()
            if not row:
                return {"ok": False, "reason": "objective_not_found"}
            replans = int(row[0] or 0)
            if replans >= self.max_replans:
                return {"ok": False, "reason": "replan_budget_exhausted", "replans": replans}
            replans += 1
            c.execute("UPDATE objectives SET replans=? WHERE id=?", (replans, objective_id))
        return {"ok": True, "replans": replans, "reason": reason}

    def complete_objective(self, objective_id: str, verified: bool = True) -> Dict[str, Any]:
        status = "completed" if verified else "failed"
        with self._conn() as c:
            c.execute("UPDATE objectives SET status=? WHERE id=?", (status, objective_id))
        return {"objective_id": objective_id, "status": status}

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM objective_tasks WHERE id=?", (task_id,)).fetchall()
            cols = [d[1] for d in c.execute("PRAGMA table_info(objective_tasks)").fetchall()]
        if not rows:
            return None
        d = dict(zip(cols, rows[0])); d.setdefault("title", d.get("objective")); return d

    def add_task(self, objective_id: str, objective: str = "", assigned_employee: str = "emp-01", dependencies=None, required_capabilities=None, verification_method: str = "", level: str = "individual_task", parent_id=None) -> str:
        tasks = self.list_tasks(objective_id)
        idx = len(tasks)
        tid = f"tsk_{uuid.uuid4().hex[:10]}"
        dep = (dependencies or [None])[-1] if dependencies else (tasks[-1]["id"] if tasks else None)
        now = time.time()
        with self._conn() as c:
            tc = self._cols(c, 'objective_tasks')
            tr = {"id": tid, "objective_id": objective_id, "idx": idx, "title": objective[:200], "objective": objective[:200], "status": "pending", "assigned_employee": assigned_employee, "depends_on": dep, "level": level, "priority": 5, "dependencies": "[]", "required_capabilities": "[]", "deliverables": "[]", "success_criteria": "[]", "budget_usd": 0.0, "permission_scope": "{}", "recovery_policy": "{}", "verification_method": verification_method, "created_at": now, "updated_at": now, "parent_id": parent_id}
            tr = {k:v for k,v in tr.items() if k in tc}
            tcols = ",".join(tr.keys()); tph = ",".join(["?"]*len(tr))
            c.execute(f"INSERT INTO objective_tasks ({tcols}) VALUES ({tph})", list(tr.values()))
        return tid
