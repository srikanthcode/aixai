"""Autonomous 24/7 Company Operating Engine for Aixphonic.

Coordinates real, persisted business execution across:
- Product Discovery & Factory (with build/test verification quality gate)
- Autonomous Task Execution (delegated across 22 AI employees + Model Gateway)
- CRM Lead Qualification (consent & opt-out enforcement)
- Email & Community Marketing Campaigns (real SMTP when configured; honest
  outbox queueing when credentials are missing — NEVER fabricates "sent")
- Verified Finance Snapshot & Audit Logging

Safety invariants (never bypassed):
- Emergency stop halts all autonomous mutations immediately.
- Opted-out or non-consented contacts are ALWAYS suppressed from outreach.
- Unverified builds cannot advance to Review/Deploy.
- Financial transfers, refunds, and credential mutations remain blocked.
"""
from __future__ import annotations

import asyncio
import os
import smtplib
import uuid
from email.message import EmailMessage
from typing import Any, Callable, Dict, List, Optional

from engines.product_factory_gate import PRODUCT_STAGES, evaluate_opportunity


class AutonomousCompanyEngine:
    def __init__(
        self,
        store: Any,
        state: Dict[str, Any],
        gateway: Any,
        employees: List[Any],
        strategic_brain: Any,
        finance_ledger: Any,
        emit_event: Callable[[str, Dict[str, Any]], Any],
    ) -> None:
        self.store = store
        self.state = state
        self.gateway = gateway
        self.employees = employees
        self.strategic_brain = strategic_brain
        self.finance_ledger = finance_ledger
        self.emit_event = emit_event

    # -- policy ------------------------------------------------------------
    def get_policy(self) -> Dict[str, Any]:
        return {
            "autonomous_internal": bool(self.store.get_setting("autonomous_internal", True)),
            "auto_email_consented": bool(self.store.get_setting("auto_email_consented", False)),
            "auto_community_drafts": bool(self.store.get_setting("auto_community_drafts", True)),
            "max_emails_per_campaign": int(self.store.get_setting("max_emails_per_campaign", 25)),
            "max_tasks_per_cycle": int(self.store.get_setting("max_tasks_per_cycle", 5)),
            "smtp_configured": self.smtp_configured(),
        }

    def update_policy(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        allowed_keys = {
            "autonomous_internal",
            "auto_email_consented",
            "auto_community_drafts",
            "max_emails_per_campaign",
            "max_tasks_per_cycle",
        }
        for key, value in updates.items():
            if key in allowed_keys:
                self.store.set_setting(key, value)
        self.store.record_audit("founder", "update_autonomy_policy", "company_settings", "ok", str(updates))
        return self.get_policy()

    @staticmethod
    def smtp_configured() -> bool:
        return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER") and os.getenv("SMTP_PASS"))

    # -- products ----------------------------------------------------------
    def discover_product(
        self,
        name: str,
        target_customer: str,
        problem: str,
        demand_score: float = 8.0,
        willingness_to_pay: float = 7.5,
        differentiation: float = 7.5,
        feasibility: float = 8.0,
        competition_risk: float = 3.5,
        compliance_ok: bool = True,
    ) -> Dict[str, Any]:
        score_res = evaluate_opportunity(
            demand_score=demand_score,
            willingness_to_pay=willingness_to_pay,
            differentiation=differentiation,
            feasibility=feasibility,
            competition_risk=competition_risk,
            compliance_ok=compliance_ok,
        )
        product_id = f"prod_{uuid.uuid4().hex[:8]}"
        stage = "Validated" if score_res["approved"] else "Rejected"
        prd = (
            f"# PRD — {name}\n"
            f"- Target Customer: {target_customer}\n"
            f"- Problem: {problem}\n"
            f"- Opportunity Score: {score_res['score']}/10 ({stage})\n"
            "- Acceptance Gate: build_verified=true AND tests_passed=true required before Review/Deploy.\n"
        )
        product = {
            "id": product_id,
            "name": name,
            "target_customer": target_customer,
            "problem": problem,
            "stage": stage,
            "opportunity_score": score_res["score"],
            "build_verified": False,
            "tests_passed": False,
            "prd": prd,
            "repo_url": None,
            "preview_url": None,
            "metadata": {"scoring": score_res},
        }
        self.store.save_product(product)
        self.state["product_count"] = len(self.store.list_products())
        self.store.record_audit("emp-04", "discover_product", product_id, stage, f"score={score_res['score']}")
        self.emit_event("product_discovered", {"product_id": product_id, "name": name, "stage": stage})
        return product

    def verify_product_build(self, product_id: str, build_verified: bool, tests_passed: bool, preview_url: Optional[str] = None, repo_url: Optional[str] = None) -> Dict[str, Any]:
        product = self.store.get_product(product_id)
        if not product:
            raise KeyError(product_id)
        product["build_verified"] = bool(build_verified)
        product["tests_passed"] = bool(tests_passed)
        if preview_url:
            product["preview_url"] = preview_url
        if repo_url:
            product["repo_url"] = repo_url
        self.store.save_product(product)
        self.store.record_audit("emp-13", "verify_product_build", product_id, "ok", f"build={build_verified}, tests={tests_passed}")
        return product

    def advance_product(self, product_id: str) -> Dict[str, Any]:
        product = self.store.get_product(product_id)
        if not product:
            raise KeyError(product_id)
        if product["stage"] == "Rejected":
            raise ValueError("Rejected products cannot advance without re-validation.")
        if product["stage"] not in PRODUCT_STAGES:
            raise ValueError(f"Unknown stage: {product['stage']}")
        idx = PRODUCT_STAGES.index(product["stage"])
        if idx + 1 >= len(PRODUCT_STAGES):
            return product
        next_stage = PRODUCT_STAGES[idx + 1]
        if next_stage in {"Review", "Deploy", "Market", "Sell"} and not (product["build_verified"] and product["tests_passed"]):
            raise RuntimeError("Quality gate blocked: build_verified and tests_passed must both be true before Review/Deploy/Market.")
        product["stage"] = next_stage
        self.store.save_product(product)
        self.store.record_audit("emp-02", "advance_product", product_id, next_stage, "")
        if next_stage == "Deploy":
            self.emit_event("product_deployed", {"product_id": product_id, "name": product["name"]})
        return product

    # -- CRM leads ---------------------------------------------------------
    def add_lead(
        self,
        name: str,
        company: str,
        email: str,
        requirement: str,
        consent_email: bool = False,
        quote_paise: int = 0,
    ) -> Dict[str, Any]:
        lead = {
            "id": f"lead_{uuid.uuid4().hex[:8]}",
            "name": name.strip(),
            "company": company.strip(),
            "email": email.strip().lower(),
            "requirement": requirement.strip(),
            "stage": "prospect",
            "quote_paise": int(quote_paise),
            "consent_email": bool(consent_email),
            "opted_out": False,
            "notes": "",
        }
        self.store.save_lead(lead)
        self.state["lead_count"] = len(self.store.list_leads())
        self.store.record_audit("emp-06", "add_lead", lead["id"], "ok", f"consent={consent_email}")
        return lead

    def qualify_lead(self, lead_id: str, quote_paise: Optional[int] = None) -> Dict[str, Any]:
        lead = self.store.get_lead(lead_id)
        if not lead:
            raise KeyError(lead_id)
        if lead["opted_out"]:
            lead["stage"] = "lost"
            lead["notes"] = "Suppressed: contact opted out."
        else:
            lead["stage"] = "qualified"
            if quote_paise is not None:
                lead["quote_paise"] = int(quote_paise)
                self.finance_ledger.quoted_paise += int(quote_paise)
        self.store.save_lead(lead)
        self.store.record_audit("emp-07", "qualify_lead", lead_id, lead["stage"], "")
        return lead

    def opt_out_lead(self, lead_id: str) -> Dict[str, Any]:
        lead = self.store.get_lead(lead_id)
        if not lead:
            raise KeyError(lead_id)
        lead["opted_out"] = True
        lead["consent_email"] = False
        self.store.save_lead(lead)
        self.store.record_audit("emp-15", "opt_out_lead", lead_id, "suppressed", lead["email"])
        return lead

    # -- marketing & compliant email dispatch ------------------------------
    def create_campaign(
        self,
        title: str,
        channel: str,
        subject: str,
        body: str,
        product_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if channel not in {"email", "community_post", "seo", "social"}:
            raise ValueError("Invalid channel")
        campaign = {
            "id": f"cmp_{uuid.uuid4().hex[:8]}",
            "product_id": product_id,
            "channel": channel,
            "title": title.strip(),
            "subject": subject.strip(),
            "body": body.strip(),
            "status": "draft",
            "eligible_count": 0,
            "sent_count": 0,
            "queued_count": 0,
            "suppressed_count": 0,
            "note": "",
        }
        self.store.save_campaign(campaign)
        self.store.record_audit("emp-16", "create_campaign", campaign["id"], "draft", channel)
        return campaign

    def _send_smtp_email(self, to_addr: str, subject: str, body: str) -> None:
        host = os.getenv("SMTP_HOST", "")
        port = int(os.getenv("SMTP_PORT", "587"))
        user = os.getenv("SMTP_USER", "")
        password = os.getenv("SMTP_PASS", "")
        from_addr = os.getenv("SMTP_FROM", user)

        msg = EmailMessage()
        msg["From"] = from_addr
        msg["To"] = to_addr
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)

    async def dispatch_campaign(self, campaign_id: str) -> Dict[str, Any]:
        if self.state.get("emergency_stop"):
            return {"ok": False, "blocked": True, "reason": "emergency_stop_active"}
        campaign = self.store.get_campaign(campaign_id)
        if not campaign:
            raise KeyError(campaign_id)

        if campaign["channel"] == "community_post":
            self.store.enqueue_outbox(
                "community_post_draft",
                {"campaign_id": campaign_id, "title": campaign["title"], "body": campaign["body"]},
                status="queued_policy_review",
            )
            campaign["status"] = "queued_policy_review"
            campaign["queued_count"] = 1
            campaign["note"] = "Prepared compliant community post draft; publish via authorized browser session or API respecting platform rules."
            self.store.save_campaign(campaign)
            self.store.record_audit("emp-16", "dispatch_campaign", campaign_id, "queued_policy_review", "community_post")
            return campaign

        if campaign["channel"] in {"seo", "social"}:
            self.store.enqueue_outbox(
                f"{campaign['channel']}_asset",
                {"campaign_id": campaign_id, "title": campaign["title"], "body": campaign["body"]},
                status="queued_ready",
            )
            campaign["status"] = "queued_ready"
            campaign["queued_count"] = 1
            campaign["note"] = f"Prepared {campaign['channel']} content artifact in outbox."
            self.store.save_campaign(campaign)
            return campaign

        # Email channel: enforce consent, opt-out suppression, and rate limit.
        policy = self.get_policy()
        leads = self.store.list_leads()
        eligible = [l for l in leads if l["consent_email"] and not l["opted_out"]]
        suppressed = len(leads) - len(eligible)
        batch = eligible[: policy["max_emails_per_campaign"]]

        sent_count = 0
        queued_count = 0
        has_smtp = self.smtp_configured()

        for lead in batch:
            personalized_body = campaign["body"].replace("{{name}}", lead["name"]).replace("{{company}}", lead["company"])
            if has_smtp and policy["auto_email_consented"]:
                try:
                    await asyncio.to_thread(self._send_smtp_email, lead["email"], campaign["subject"], personalized_body)
                    sent_count += 1
                    self.store.enqueue_outbox(
                        "email_sent",
                        {"campaign_id": campaign_id, "to": lead["email"], "subject": campaign["subject"]},
                        status="sent",
                    )
                except Exception as exc:
                    queued_count += 1
                    self.store.enqueue_outbox(
                        "email_failed",
                        {"campaign_id": campaign_id, "to": lead["email"], "error": str(exc)},
                        status="failed",
                    )
            else:
                queued_count += 1
                self.store.enqueue_outbox(
                    "email_draft",
                    {"campaign_id": campaign_id, "to": lead["email"], "subject": campaign["subject"], "body": personalized_body},
                    status="queued_missing_smtp_or_policy" if not has_smtp else "queued_auto_email_disabled",
                )

        campaign["eligible_count"] = len(batch)
        campaign["sent_count"] = sent_count
        campaign["queued_count"] = queued_count
        campaign["suppressed_count"] = suppressed
        if sent_count > 0 and queued_count == 0:
            campaign["status"] = "dispatched"
            campaign["note"] = f"Sent {sent_count} SMTP emails to consented leads."
        elif has_smtp and not policy["auto_email_consented"]:
            campaign["status"] = "queued_auto_email_disabled"
            campaign["note"] = "SMTP configured; enable auto_email_consented policy to send automatically."
        else:
            campaign["status"] = "queued_missing_email_credentials" if not has_smtp else "partial"
            campaign["note"] = "Honest outbox queue: configure SMTP_HOST/SMTP_USER/SMTP_PASS to actually deliver emails."

        self.store.save_campaign(campaign)
        self.store.record_audit("emp-08", "dispatch_campaign", campaign_id, campaign["status"], f"sent={sent_count}, queued={queued_count}, suppressed={suppressed}")
        return campaign

    # -- task execution ----------------------------------------------------
    def _find_employee(self, emp_id: Optional[str]) -> Optional[Any]:
        if not emp_id:
            return None
        return next((e for e in self.employees if e.id == emp_id), None)

    async def execute_task(self, task_id: str) -> Dict[str, Any]:
        if self.state.get("emergency_stop"):
            return {"ok": False, "blocked": True, "reason": "emergency_stop_active"}
        tasks = self.state.get("tasks", [])
        task = next((t for t in tasks if t.get("id") == task_id), None)
        if not task:
            return {"ok": False, "error": "task_not_found"}

        # Check dependencies.
        deps = task.get("depends_on") or []
        for dep_id in deps:
            dep = next((t for t in tasks if t.get("id") == dep_id), None)
            if dep and dep.get("status") not in {"completed", "completed_deterministic"}:
                return {"ok": False, "blocked": True, "reason": f"waiting_on_dependency:{dep_id}"}

        emp = self._find_employee(task.get("assigned_to"))
        fallback_chain = emp.fallback_chain if emp else ["cheaperinference/nemotron-3.5-lightning-free"]
        if emp:
            emp.status = "working"

        prompt = task.get("instruction") or task.get("title") or ""
        try:
            res = await self.gateway.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"You are {emp.name if emp else 'an Aixphonic AI Employee'}. "
                            "Execute this internal task concisely with concrete next steps. Never fabricate external actions or revenue."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                fallback_chain=fallback_chain,
                max_tokens=450,
            )
            if res.get("deferred"):
                # Task remains honestly marked deferred (never faked as completed by an LLM).
                task["status"] = "deferred"
                task["result_summary"] = f"Deferred: all models unavailable ({len(res.get('errors', []))} attempted)."
                self.emit_event("task_failed", {"task_id": task_id, "reason": "all_models_unavailable"})
            else:
                choices = res.get("choices") or []
                content = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
                task["status"] = "completed"
                task["model_used"] = res.get("_gateway_model")
                task["result_summary"] = content[:800] if content else "Completed with empty content."
                self.emit_event("task_completed", {"task_id": task_id, "model_used": task.get("model_used")})

            self.store.save_task(
                task_id=task["id"],
                instruction=prompt,
                status=task["status"],
                assigned_to=task.get("assigned_to") or "unassigned",
                model_used=task.get("model_used"),
                requires_approval=bool(task.get("requires_approval", False)),
                department=task.get("department", ""),
                source_intent=task.get("source_intent", ""),
                result_summary=task.get("result_summary"),
                depends_on=deps,
            )
            self.store.record_audit(task.get("assigned_to") or "system", "execute_task", task_id, task["status"], task.get("result_summary") or "")
            return {"ok": True, "task": task}
        finally:
            if emp:
                emp.status = "idle"

    # -- full 24/7 autonomous cycle ----------------------------------------
    async def run_autonomous_cycle(self, trigger: str = "manual") -> Dict[str, Any]:
        if self.state.get("emergency_stop"):
            return {"status": "halted_emergency_stop", "trigger": trigger}

        policy = self.get_policy()
        products = self.store.list_products()
        leads = self.store.list_leads()
        self.state["product_count"] = len(products)
        self.state["lead_count"] = len(leads)

        snapshot = {
            "verified_revenue_inr": self.state.get("verified_revenue_inr", 0.0),
            "task_count": len(self.state.get("tasks", [])),
            "deferred_task_count": sum(1 for t in self.state.get("tasks", []) if t.get("status") == "deferred"),
            "emergency_stop": False,
            "employees_count": len(self.employees),
            "product_count": len(products),
            "lead_count": len(leads),
        }
        analysis = self.strategic_brain.analyze_snapshot(snapshot)

        executed_tasks: List[Dict[str, Any]] = []
        if policy["autonomous_internal"]:
            queued = [
                t for t in self.state.get("tasks", [])
                if t.get("status") == "queued" and not t.get("requires_approval")
            ][: policy["max_tasks_per_cycle"]]
            for t in queued:
                res = await self.execute_task(t["id"])
                executed_tasks.append({"id": t["id"], "status": (res.get("task") or {}).get("status", "blocked")})

        # Advance eligible products up to Test (never past Review/Deploy without verified build & tests).
        advanced_products: List[str] = []
        for p in products:
            if p["stage"] in {"Validated", "Plan", "Design", "Develop"}:
                try:
                    updated = self.advance_product(p["id"])
                    advanced_products.append(f"{updated['id']}:{updated['stage']}")
                except Exception:
                    pass

        summary = {
            "trigger": trigger,
            "policy": policy,
            "analysis": analysis,
            "tasks_attempted": executed_tasks,
            "products_advanced": advanced_products,
            "finance": self.finance_ledger.summary(),
            "employees_total": len(self.employees),
            "products_total": len(products),
            "leads_total": len(leads),
        }
        cycle_id = self.store.record_cycle(trigger, "completed", summary)
        self.store.record_audit("ai_ceo", "autonomous_cycle", cycle_id, "completed", f"tasks={len(executed_tasks)}, products={len(advanced_products)}")
        return {"cycle_id": cycle_id, "status": "completed", **summary}
