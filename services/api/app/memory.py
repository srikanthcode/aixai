import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List


class ExecutiveMemory:
    """Persistent SQLite-backed memory for AI CEO preferences, decisions, and context."""

    def __init__(self, db_path: str = "aixphonic_memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(category, key)
                )
                """
            )

    def set(self, category: str, key: str, value: Any) -> None:
        serialized = json.dumps(value, ensure_ascii=False)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO memories (category, key, value)
                VALUES (?, ?, ?)
                ON CONFLICT(category, key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (category, key, serialized),
            )

    def get(self, category: str, key: str) -> Any:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT value FROM memories WHERE category = ? AND key = ?",
                (category, key),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def list_category(self, category: str) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT key, value, updated_at FROM memories WHERE category = ? ORDER BY updated_at DESC",
                (category,),
            ).fetchall()
        return [{"key": r[0], "value": json.loads(r[1]), "updated_at": r[2]} for r in rows]
