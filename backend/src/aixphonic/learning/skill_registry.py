"""Skill lifecycle and experience learning."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any, Dict, Optional


class SkillRegistry:
    def __init__(self, db_path: str = "aixphonic_memory.db", audit_fn=None):
        self.db_path = db_path
        self.audit_fn = audit_fn
        self._init()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _cols(self, c):
        return {r[1] for r in c.execute("PRAGMA table_info(skills)").fetchall()}

    def _init(self) -> None:
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS skills (
                    skill_id TEXT PRIMARY KEY, name TEXT, version TEXT, description TEXT,
                    execution_steps TEXT, approval_status TEXT, test_status TEXT, active INTEGER DEFAULT 0
                )
            """)

    def _id_col(self, c):
        cols = self._cols(c)
        return "skill_id" if "skill_id" in cols else "id"

    def propose(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        sid = f"skill_{uuid.uuid4().hex[:10]}"
        now = time.time()
        row = {
            "skill_id": sid, "id": sid, "name": spec.get("name"), "version": spec.get("version", "1.0.0"),
            "description": spec.get("description", ""), "category": spec.get("category", "general"),
            "required_capabilities": json.dumps(spec.get("required_capabilities", [])),
            "required_permissions": json.dumps(spec.get("required_permissions", [])),
            "input_schema": json.dumps(spec.get("input_schema", {})),
            "execution_steps": json.dumps(spec.get("execution_steps", [])),
            "verification_rules": json.dumps(spec.get("verification_rules", [])),
            "recovery_policy": json.dumps(spec.get("recovery_policy", {})),
            "source_provenance": json.dumps(spec.get("source_provenance", {})),
            "test_status": "pending", "approval_status": "pending", "active": 0,
            "retired": 0, "use_count": 0, "success_count": 0, "created_at": now, "updated_at": now,
            "candidate": json.dumps(spec), "status": "proposed",
        }
        with self._conn() as c:
            cols = self._cols(c)
            row = {k: v for k, v in row.items() if k in cols}
            keys = ",".join(row.keys()); ph = ",".join(["?"] * len(row))
            try:
                c.execute(f"INSERT INTO skills ({keys}) VALUES ({ph})", list(row.values()))
            except Exception:
                # existing on-disk schema may enforce unique (name,version)
                row["version"] = row.get("version", "1.0.0") + "+" + sid[-6:]
                if "id" in row: row["id"] = sid
                if "skill_id" in row: row["skill_id"] = sid
                row = {k: v for k, v in row.items() if k in cols}
                keys = ",".join(row.keys()); ph = ",".join(["?"] * len(row))
                c.execute(f"INSERT INTO skills ({keys}) VALUES ({ph})", list(row.values()))
        return {"skill_id": sid, "approval_status": "pending"}

    def record_test(self, skill_id: str, passed: bool, note: str = "") -> Dict[str, Any]:
        status = "passed" if passed else "failed"
        with self._conn() as c:
            idc = self._id_col(c)
            c.execute(f"UPDATE skills SET test_status=? WHERE {idc}=?", (status, skill_id))
        return {"skill_id": skill_id, "test_status": status, "note": note}

    def approve(self, skill_id: str, activate_previous: bool = False) -> Dict[str, Any]:
        with self._conn() as c:
            idc = self._id_col(c)
            row = c.execute(f"SELECT name,test_status FROM skills WHERE {idc}=?", (skill_id,)).fetchone()
            if not row:
                return {"ok": False, "reason": "skill_not_found"}
            name, test_status = row
            if test_status != "passed":
                return {"ok": False, "reason": "tests_required"}
            c.execute(f"UPDATE skills SET active=0 WHERE name=? AND {idc}!=?", (name, skill_id))
            c.execute(f"UPDATE skills SET approval_status='approved', active=1 WHERE {idc}=?", (skill_id,))
        return {"ok": True, "skill_id": skill_id, "activated": True}

    def get_active(self, name: str) -> Optional[Dict[str, Any]]:
        with self._conn() as c:
            row = c.execute("SELECT * FROM skills WHERE name=? AND active=1 ORDER BY rowid DESC LIMIT 1", (name,)).fetchone()
            if not row:
                return None
            cols = [d[1] for d in c.execute("PRAGMA table_info(skills)").fetchall()]
        d = dict(zip(cols, row))
        d["skill_id"] = d.get("skill_id") or d.get("id")
        try: d["execution_steps"] = json.loads(d.get("execution_steps") or "[]")
        except Exception: pass
        return d

    def rollback(self, name: str, version: str) -> Dict[str, Any]:
        with self._conn() as c:
            idc = self._id_col(c)
            row = c.execute(f"SELECT {idc} FROM skills WHERE name=? AND version=? AND approval_status='approved'", (name, version)).fetchone()
            if not row:
                return {"ok": False, "reason": "version_not_found"}
            c.execute("UPDATE skills SET active=0 WHERE name=?", (name,))
            c.execute(f"UPDATE skills SET active=1 WHERE {idc}=?", (row[0],))
        return {"ok": True, "name": name, "version": version}

    def retire(self, skill_id: str) -> Dict[str, Any]:
        with self._conn() as c:
            idc = self._id_col(c)
            c.execute(f"UPDATE skills SET approval_status='retired', active=0 WHERE {idc}=?", (skill_id,))
        return {"ok": True, "skill_id": skill_id, "approval_status": "retired"}


class ExperienceLearningEngine:
    def __init__(self, registry: SkillRegistry, memory: Any = None):
        self.registry = registry
        self.memory = memory

    def review_completed_task(self, task: Dict[str, Any], steps: list) -> Dict[str, Any]:
        name = (task.get("title") or task.get("source_intent") or "learned_task").lower().replace(" ", "_")[:40]
        spec = {
            "name": name,
            "version": "1.0.0",
            "description": f"Learned from task {task.get('id', '')}",
            "execution_steps": steps[-1].get("actions", []) if steps else [],
        }
        proposed = self.registry.propose(spec)
        if self.memory is not None:
            try:
                self.memory.write("company", f"skill_proposal:{proposed['skill_id']}", {"task_id": task.get("id")}, provenance="experience_learning", access_scope="company")
            except Exception:
                pass
        return {"proposed_skill": proposed}
