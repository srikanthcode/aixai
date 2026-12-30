"""Durable SQLite/PostgreSQL-compatible Store for the complete Aixphonic OS.

Persists:
- tasks (survive restarts)
- outbox_events (transactional outbox + queued email/community dispatches)
- audit_logs (immutable action history)
- approvals (founder authorization queue)
- company_settings (emergency_stop, autonomy policies)
- payments & expenses (exact integer paise — never float)
- products (Discovery -> Validate -> Plan -> Build -> Test -> Review -> Deploy -> Growth)
- crm_leads (with consent_email and opted_out suppression flags)
- campaigns (email & community campaigns with real dispatch counts)
- autonomous_cycles (24/7 loop execution history)
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional


class DurableStore:
    def __init__(self, db_path: str = "aixphonic_memory.db"):
        self.db_path = db_path
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    instruction TEXT NOT NULL,
                    status TEXT NOT NULL,
                    assigned_to TEXT NOT NULL,
                    department TEXT DEFAULT '',
                    source_intent TEXT DEFAULT '',
                    model_used TEXT,
                    result_summary TEXT,
                    requires_approval INTEGER DEFAULT 0,
                    depends_on TEXT DEFAULT '[]',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS outbox_events (
                    event_id TEXT PRIMARY KEY,
                    correlation_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    resource TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    detail TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    requested_by TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS company_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS payments (
                    event_id TEXT PRIMARY KEY,
                    amount_paise INTEGER NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'INR',
                    raw_payload TEXT NOT NULL,
                    verified_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS expenses (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount_paise INTEGER NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    target_customer TEXT NOT NULL,
                    problem TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    opportunity_score REAL DEFAULT 0.0,
                    build_verified INTEGER DEFAULT 0,
                    tests_passed INTEGER DEFAULT 0,
                    prd TEXT,
                    repo_url TEXT,
                    preview_url TEXT,
                    metadata TEXT DEFAULT '{}',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS crm_leads (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    company TEXT NOT NULL,
                    email TEXT NOT NULL,
                    requirement TEXT NOT NULL,
                    stage TEXT NOT NULL DEFAULT 'prospect',
                    quote_paise INTEGER DEFAULT 0,
                    consent_email INTEGER DEFAULT 0,
                    opted_out INTEGER DEFAULT 0,
                    notes TEXT DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    product_id TEXT,
                    channel TEXT NOT NULL,
                    title TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'draft',
                    eligible_count INTEGER DEFAULT 0,
                    sent_count INTEGER DEFAULT 0,
                    queued_count INTEGER DEFAULT 0,
                    suppressed_count INTEGER DEFAULT 0,
                    note TEXT DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS autonomous_cycles (
                    id TEXT PRIMARY KEY,
                    trigger TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            # Safe additive column migration for older DB files.
            existing_cols = {r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()}
            for col, ddl in [
                ("department", "TEXT DEFAULT ''"),
                ("source_intent", "TEXT DEFAULT ''"),
                ("result_summary", "TEXT"),
                ("depends_on", "TEXT DEFAULT '[]'"),
            ]:
                if col not in existing_cols:
                    conn.execute(f"ALTER TABLE tasks ADD COLUMN {col} {ddl}")

    # -- settings ----------------------------------------------------------
    def set_setting(self, key: str, value: Any) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO company_settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
                """,
                (key, json.dumps(value, ensure_ascii=False)),
            )

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM company_settings WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def all_settings(self) -> Dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM company_settings").fetchall()
        return {r[0]: json.loads(r[1]) for r in rows}

    # -- tasks -------------------------------------------------------------
    def save_task(
        self,
        task_id: str,
        instruction: str,
        status: str,
        assigned_to: str,
        model_used: Optional[str] = None,
        requires_approval: bool = False,
        department: str = "",
        source_intent: str = "",
        result_summary: Optional[str] = None,
        depends_on: Optional[List[str]] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (
                    id, instruction, status, assigned_to, department, source_intent,
                    model_used, result_summary, requires_approval, depends_on
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    model_used = COALESCE(excluded.model_used, tasks.model_used),
                    result_summary = COALESCE(excluded.result_summary, tasks.result_summary),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    task_id,
                    instruction,
                    status,
                    assigned_to or "unassigned",
                    department,
                    source_intent,
                    model_used,
                    result_summary,
                    int(requires_approval),
                    json.dumps(depends_on or []),
                ),
            )

    def list_tasks(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, instruction, status, assigned_to, department, source_intent,
                       model_used, result_summary, requires_approval, depends_on, created_at
                FROM tasks ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "id": r[0],
                "instruction": r[1],
                "title": r[1],
                "status": r[2],
                "assigned_to": r[3],
                "department": r[4],
                "source_intent": r[5],
                "model_used": r[6],
                "result_summary": r[7],
                "requires_approval": bool(r[8]),
                "depends_on": json.loads(r[9] or "[]"),
                "created_at": r[10],
            }
            for r in rows
        ]

    # -- outbox ------------------------------------------------------------
    def enqueue_outbox(self, event_type: str, payload: Dict[str, Any], correlation_id: Optional[str] = None, status: str = "pending") -> str:
        event_id = str(uuid.uuid4())
        corr = correlation_id or event_id
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO outbox_events (event_id, correlation_id, event_type, payload, status) VALUES (?, ?, ?, ?, ?)",
                (event_id, corr, event_type, json.dumps(payload, ensure_ascii=False), status),
            )
        return event_id

    def mark_outbox_processed(self, event_id: str, status: str = "processed") -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE outbox_events SET status = ? WHERE event_id = ?",
                (status, event_id),
            )
            return cur.rowcount > 0

    def list_outbox(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT event_id, correlation_id, event_type, payload, status, created_at FROM outbox_events ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "event_id": r[0],
                "correlation_id": r[1],
                "event_type": r[2],
                "payload": json.loads(r[3]),
                "status": r[4],
                "created_at": r[5],
            }
            for r in rows
        ]

    # -- audit logs --------------------------------------------------------
    def record_audit(self, actor: str, action: str, resource: str, outcome: str, detail: str = "") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_logs (actor, action, resource, outcome, detail) VALUES (?, ?, ?, ?, ?)",
                (actor, action, resource, outcome, detail[:1000]),
            )

    def list_audit_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, actor, action, resource, outcome, detail, created_at FROM audit_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r[0],
                "actor": r[1],
                "action": r[2],
                "resource": r[3],
                "outcome": r[4],
                "detail": r[5],
                "created_at": r[6],
            }
            for r in rows
        ]

    # -- approvals ---------------------------------------------------------
    def create_approval(self, title: str, requested_by: str, risk_level: str, payload: Dict[str, Any]) -> str:
        approval_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO approvals (id, title, requested_by, risk_level, payload) VALUES (?, ?, ?, ?, ?)",
                (approval_id, title, requested_by, risk_level, json.dumps(payload, ensure_ascii=False)),
            )
        return approval_id

    def list_approvals(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT id, title, requested_by, risk_level, payload, status, created_at FROM approvals WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, title, requested_by, risk_level, payload, status, created_at FROM approvals ORDER BY created_at DESC"
                ).fetchall()
        return [
            {
                "id": r[0],
                "title": r[1],
                "requested_by": r[2],
                "risk_level": r[3],
                "payload": json.loads(r[4]),
                "status": r[5],
                "created_at": r[6],
            }
            for r in rows
        ]

    def resolve_approval(self, approval_id: str, decision: str) -> bool:
        if decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be 'approved' or 'rejected'")
        with self._connect() as conn:
            cur = conn.execute("UPDATE approvals SET status = ? WHERE id = ?", (decision, approval_id))
            return cur.rowcount > 0

    # -- payments & expenses -----------------------------------------------
    def record_payment(
        self,
        event_id: str,
        amount_paise: int,
        raw_payload: Dict[str, Any],
        verified_at: Optional[str] = None,
    ) -> bool:
        with self._connect() as conn:
            try:
                if verified_at is None:
                    conn.execute(
                        "INSERT INTO payments (event_id, amount_paise, raw_payload) VALUES (?, ?, ?)",
                        (event_id, amount_paise, json.dumps(raw_payload, ensure_ascii=False)),
                    )
                else:
                    conn.execute(
                        "INSERT INTO payments (event_id, amount_paise, raw_payload, verified_at) "
                        "VALUES (?, ?, ?, ?)",
                        (
                            event_id,
                            amount_paise,
                            json.dumps(raw_payload, ensure_ascii=False),
                            verified_at,
                        ),
                    )
                return True
            except sqlite3.IntegrityError:
                return False

    def load_payments(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT event_id, amount_paise, currency, verified_at FROM payments ORDER BY verified_at DESC").fetchall()
        return [{"event_id": r[0], "amount_paise": r[1], "currency": r[2], "verified_at": r[3]} for r in rows]

    def record_expense(
        self,
        category: str,
        description: str,
        amount_paise: int,
        created_at: Optional[str] = None,
    ) -> str:
        exp_id = f"exp_{uuid.uuid4().hex[:10]}"
        with self._connect() as conn:
            if created_at is None:
                conn.execute(
                    "INSERT INTO expenses (id, category, description, amount_paise) VALUES (?, ?, ?, ?)",
                    (exp_id, category, description, amount_paise),
                )
            else:
                conn.execute(
                    "INSERT INTO expenses (id, category, description, amount_paise, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (exp_id, category, description, amount_paise, created_at),
                )
        return exp_id

    def load_expenses(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT id, category, description, amount_paise, created_at FROM expenses ORDER BY created_at DESC").fetchall()
        return [{"id": r[0], "category": r[1], "description": r[2], "amount_paise": r[3], "created_at": r[4]} for r in rows]

    # -- products ----------------------------------------------------------
    def save_product(self, product: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO products (
                    id, name, target_customer, problem, stage, opportunity_score,
                    build_verified, tests_passed, prd, repo_url, preview_url, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    stage = excluded.stage,
                    opportunity_score = excluded.opportunity_score,
                    build_verified = excluded.build_verified,
                    tests_passed = excluded.tests_passed,
                    prd = excluded.prd,
                    repo_url = excluded.repo_url,
                    preview_url = excluded.preview_url,
                    metadata = excluded.metadata,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    product["id"],
                    product["name"],
                    product["target_customer"],
                    product["problem"],
                    product["stage"],
                    float(product.get("opportunity_score", 0.0)),
                    int(bool(product.get("build_verified", False))),
                    int(bool(product.get("tests_passed", False))),
                    product.get("prd"),
                    product.get("repo_url"),
                    product.get("preview_url"),
                    json.dumps(product.get("metadata", {}), ensure_ascii=False),
                ),
            )

    def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                """
                SELECT id, name, target_customer, problem, stage, opportunity_score,
                       build_verified, tests_passed, prd, repo_url, preview_url, metadata, created_at, updated_at
                FROM products WHERE id = ?
                """,
                (product_id,),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r[0], "name": r[1], "target_customer": r[2], "problem": r[3],
            "stage": r[4], "opportunity_score": r[5],
            "build_verified": bool(r[6]), "tests_passed": bool(r[7]),
            "prd": r[8], "repo_url": r[9], "preview_url": r[10],
            "metadata": json.loads(r[11] or "{}"),
            "created_at": r[12], "updated_at": r[13],
        }

    def list_products(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, target_customer, problem, stage, opportunity_score,
                       build_verified, tests_passed, prd, repo_url, preview_url, metadata, created_at, updated_at
                FROM products ORDER BY updated_at DESC
                """
            ).fetchall()
        return [
            {
                "id": r[0], "name": r[1], "target_customer": r[2], "problem": r[3],
                "stage": r[4], "opportunity_score": r[5],
                "build_verified": bool(r[6]), "tests_passed": bool(r[7]),
                "prd": r[8], "repo_url": r[9], "preview_url": r[10],
                "metadata": json.loads(r[11] or "{}"),
                "created_at": r[12], "updated_at": r[13],
            }
            for r in rows
        ]

    # -- crm leads ---------------------------------------------------------
    def save_lead(self, lead: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO crm_leads (
                    id, name, company, email, requirement, stage, quote_paise, consent_email, opted_out, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    stage = excluded.stage,
                    quote_paise = excluded.quote_paise,
                    consent_email = excluded.consent_email,
                    opted_out = excluded.opted_out,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    lead["id"], lead["name"], lead["company"], lead["email"].lower().strip(),
                    lead["requirement"], lead.get("stage", "prospect"),
                    int(lead.get("quote_paise", 0)),
                    int(bool(lead.get("consent_email", False))),
                    int(bool(lead.get("opted_out", False))),
                    lead.get("notes", ""),
                ),
            )

    def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                "SELECT id, name, company, email, requirement, stage, quote_paise, consent_email, opted_out, notes, created_at FROM crm_leads WHERE id = ?",
                (lead_id,),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r[0], "name": r[1], "company": r[2], "email": r[3],
            "requirement": r[4], "stage": r[5], "quote_paise": r[6],
            "consent_email": bool(r[7]), "opted_out": bool(r[8]),
            "notes": r[9], "created_at": r[10],
        }

    def list_leads(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, company, email, requirement, stage, quote_paise, consent_email, opted_out, notes, created_at FROM crm_leads ORDER BY updated_at DESC"
            ).fetchall()
        return [
            {
                "id": r[0], "name": r[1], "company": r[2], "email": r[3],
                "requirement": r[4], "stage": r[5], "quote_paise": r[6],
                "consent_email": bool(r[7]), "opted_out": bool(r[8]),
                "notes": r[9], "created_at": r[10],
            }
            for r in rows
        ]

    # -- campaigns ---------------------------------------------------------
    def save_campaign(self, c: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO campaigns (
                    id, product_id, channel, title, subject, body, status,
                    eligible_count, sent_count, queued_count, suppressed_count, note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    eligible_count = excluded.eligible_count,
                    sent_count = excluded.sent_count,
                    queued_count = excluded.queued_count,
                    suppressed_count = excluded.suppressed_count,
                    note = excluded.note,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    c["id"], c.get("product_id"), c["channel"], c["title"],
                    c["subject"], c["body"], c.get("status", "draft"),
                    int(c.get("eligible_count", 0)), int(c.get("sent_count", 0)),
                    int(c.get("queued_count", 0)), int(c.get("suppressed_count", 0)),
                    c.get("note", ""),
                ),
            )

    def get_campaign(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                """
                SELECT id, product_id, channel, title, subject, body, status,
                       eligible_count, sent_count, queued_count, suppressed_count, note, created_at
                FROM campaigns WHERE id = ?
                """,
                (campaign_id,),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r[0], "product_id": r[1], "channel": r[2], "title": r[3],
            "subject": r[4], "body": r[5], "status": r[6],
            "eligible_count": r[7], "sent_count": r[8],
            "queued_count": r[9], "suppressed_count": r[10],
            "note": r[11], "created_at": r[12],
        }

    def list_campaigns(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, product_id, channel, title, subject, body, status,
                       eligible_count, sent_count, queued_count, suppressed_count, note, created_at
                FROM campaigns ORDER BY updated_at DESC
                """
            ).fetchall()
        return [
            {
                "id": r[0], "product_id": r[1], "channel": r[2], "title": r[3],
                "subject": r[4], "body": r[5], "status": r[6],
                "eligible_count": r[7], "sent_count": r[8],
                "queued_count": r[9], "suppressed_count": r[10],
                "note": r[11], "created_at": r[12],
            }
            for r in rows
        ]

    # -- autonomous cycles -------------------------------------------------
    def record_cycle(self, trigger: str, status: str, summary: Dict[str, Any]) -> str:
        cycle_id = f"cyc_{uuid.uuid4().hex[:10]}"
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO autonomous_cycles (id, trigger, status, summary) VALUES (?, ?, ?, ?)",
                (cycle_id, trigger, status, json.dumps(summary, ensure_ascii=False)),
            )
        return cycle_id

    def list_cycles(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, trigger, status, summary, created_at FROM autonomous_cycles ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"id": r[0], "trigger": r[1], "status": r[2], "summary": json.loads(r[3]), "created_at": r[4]}
            for r in rows
        ]
