"""Persistent founder conversation history for the AI CEO.

Spec Section 2: the founder must be able to return days later and continue
without repeating context. Conversations are stored in the same SQLite
database as executive memory, with language and intent metadata.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional


class ConversationStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    language TEXT,
                    intent TEXT,
                    model_used TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_conv_session ON conversations(session_id)"
            )

    def append(
        self,
        session_id: str,
        role: str,
        content: str,
        language: Optional[str] = None,
        intent: Optional[str] = None,
        model_used: Optional[str] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO conversations (session_id, role, content, language, intent, model_used)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, role, content, language, intent, model_used),
            )

    def history(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content, language, intent, model_used, created_at
                FROM conversations WHERE session_id = ?
                ORDER BY id DESC LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        rows.reverse()
        return [
            {
                "role": r[0],
                "content": r[1],
                "language": r[2],
                "intent": r[3],
                "model_used": r[4],
                "created_at": r[5],
            }
            for r in rows
        ]

    def recent_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT session_id, MAX(created_at) AS last_active, COUNT(*) AS message_count
                FROM conversations GROUP BY session_id
                ORDER BY last_active DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {"session_id": r[0], "last_active": r[1], "message_count": r[2]}
            for r in rows
        ]
