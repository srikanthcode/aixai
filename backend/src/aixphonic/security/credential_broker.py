"""Scoped credential broker: encrypted at rest, never logged, revocable."""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
from typing import Any, Dict, List, Optional


class CredentialBroker:
    def __init__(self, db_path: str = "aixphonic_memory.db", master_secret: str = "dev-secret", audit_fn=None):
        self.db_path = db_path
        self.master_secret = master_secret
        self.audit_fn = audit_fn
        self._init()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init(self) -> None:
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS credentials (
                    name TEXT PRIMARY KEY, provider TEXT, scope TEXT, ciphertext TEXT, revoked INTEGER DEFAULT 0
                )
            """)

    def _keystream(self, n: int) -> bytes:
        key = hashlib.sha256(self.master_secret.encode("utf-8")).digest()
        out = b""
        counter = 0
        while len(out) < n:
            out += hashlib.sha256(key + counter.to_bytes(4, "big")).digest()
            counter += 1
        return out[:n]

    def _encrypt(self, plaintext: str) -> str:
        raw = plaintext.encode("utf-8")
        ks = self._keystream(len(raw))
        return base64.b64encode(bytes(a ^ b for a, b in zip(raw, ks))).decode("ascii")

    def _decrypt(self, ciphertext: str) -> str:
        raw = base64.b64decode(ciphertext.encode("ascii"))
        ks = self._keystream(len(raw))
        return bytes(a ^ b for a, b in zip(raw, ks)).decode("utf-8")

    def put(self, name: str, provider: str, scope: str, secret: str) -> Dict[str, Any]:
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO credentials (name,provider,scope,ciphertext,revoked) VALUES (?,?,?,?,0)",
                      (name, provider, scope, self._encrypt(secret)))
        return {"ok": True, "name": name}

    def get(self, name: str, requester: str = "", authorized_scope: str = "") -> Optional[str]:
        with self._conn() as c:
            row = c.execute("SELECT scope,ciphertext,revoked FROM credentials WHERE name=?", (name,)).fetchone()
        if not row:
            return None
        scope, ciphertext, revoked = row
        if revoked:
            return None
        scopes = {s.strip() for s in (scope or "").split(",") if s.strip()}
        if authorized_scope and authorized_scope not in scopes:
            return None
        return self._decrypt(ciphertext)

    def list_metadata(self) -> List[Dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT name,provider,scope,revoked FROM credentials").fetchall()
        return [{"name": r[0], "provider": r[1], "scope": r[2], "revoked": bool(r[3])} for r in rows]

    def revoke(self, name: str) -> Dict[str, Any]:
        with self._conn() as c:
            c.execute("UPDATE credentials SET revoked=1 WHERE name=?", (name,))
        return {"ok": True, "revoked": True, "name": name}

    @staticmethod
    def assert_no_secret_leak(text: str, secrets: List[str]) -> bool:
        return not any(s and s in (text or "") for s in secrets)
