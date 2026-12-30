"""Layered memory with provenance, confidence, scope, retention and secret guard."""
from __future__ import annotations

import json
import re
import sqlite3
import time
from typing import Any, Dict, List, Optional

SECRET_PAT = re.compile(r"(api[_-]?key|secret|password|token|sk-[A-Za-z0-9]+|ghp_[A-Za-z0-9]+)", re.I)
LAYERS = ("founder", "company", "employee", "task", "session")


class LayeredMemory:
    def __init__(self, db_path: str = "aixphonic_memory.db", retention_seconds: int | None = None):
        self.db_path = db_path
        self.retention_seconds = retention_seconds
        self._init()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init(self) -> None:
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS layered_memory (
                    scope TEXT, key TEXT, value TEXT, provenance TEXT, confidence REAL,
                    access_scope TEXT, created_at REAL,
                    PRIMARY KEY(scope, key)
                )
            """)

    def _contains_secret(self, value: Any) -> bool:
        return bool(SECRET_PAT.search(json.dumps(value, ensure_ascii=False)))

    def write(self, scope: str, key: str, value: Any, *, provenance: str = "", confidence: float = 1.0, access_scope: str = "company") -> Dict[str, Any]:
        if self._contains_secret(value):
            raise ValueError("secret_value_rejected")
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO layered_memory (scope,key,value,provenance,confidence,access_scope,created_at) VALUES (?,?,?,?,?,?,?)",
                      (scope, key, json.dumps(value), provenance, float(confidence), access_scope, time.time()))
        return {"ok": True, "scope": scope, "key": key}

    def _allowed(self, access_scope: str, actor: str) -> bool:
        if access_scope == "founder":
            return actor in {"founder", "admin"}
        return True

    def get(self, scope: str, key: str, *, actor: str = "founder") -> Optional[Dict[str, Any]]:
        with self._conn() as c:
            row = c.execute("SELECT value,provenance,confidence,access_scope,created_at FROM layered_memory WHERE scope=? AND key=?", (scope, key)).fetchone()
        if not row:
            return None
        value, provenance, confidence, access_scope, created_at = row
        if self.retention_seconds is not None and self.retention_seconds > 0 and (time.time() - created_at > self.retention_seconds):
            self.delete(scope, key)
            return None
        if not self._allowed(access_scope, actor):
            return None
        return {"scope": scope, "key": key, "value": json.loads(value), "provenance": provenance, "confidence": confidence, "access_scope": access_scope}

    def search(self, query: str, *, actor: str = "founder") -> List[Dict[str, Any]]:
        tokens = [t for t in (query or "").lower().split() if t]
        with self._conn() as c:
            rows = c.execute("SELECT scope,key,value,provenance,confidence,access_scope,created_at FROM layered_memory").fetchall()
        out = []
        for scope, key, value, provenance, confidence, access_scope, created_at in rows:
            if not self._allowed(access_scope, actor):
                continue
            blob = f"{scope} {key} {value}".lower()
            if not tokens or all(t in blob for t in tokens):
                out.append({"scope": scope, "key": key, "value": json.loads(value), "provenance": provenance, "confidence": confidence})
        return out

    def delete(self, scope: str, key: str) -> Dict[str, Any]:
        with self._conn() as c:
            c.execute("DELETE FROM layered_memory WHERE scope=? AND key=?", (scope, key))
        return {"ok": True}
