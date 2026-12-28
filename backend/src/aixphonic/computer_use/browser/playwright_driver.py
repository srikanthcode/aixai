"""Hybrid Browser Automation Driver (Playwright + Isolated Semantic DOM Engine)."""
from typing import Any, Callable, Dict, Optional

from aixphonic.computer_use.contracts import BrowserActionContract, Observation
from aixphonic.computer_use.perception.observation_builder import build_semantic_observation
from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker


class IsolatedBrowserDriver:
    """Validates origins, targets, roles, and labels; never fabricates stale clicks."""

    def __init__(
        self,
        broker: Optional[ComputerUsePermissionBroker] = None,
        page_fetcher: Optional[Callable[[str], str]] = None,
    ):
        self.broker = broker or ComputerUsePermissionBroker()
        self.page_fetcher = page_fetcher
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def open_session(self, session_id: str, owner_employee: str) -> Dict[str, Any]:
        self.sessions[session_id] = {
            "session_id": session_id,
            "owner": owner_employee,
            "url": "about:blank",
            "html": "",
            "form_values": {},
            "observation": None,
            "isolated_profile": f"profile_{session_id}",
        }
        return self.sessions[session_id]

    async def navigate(self, session_id: str, url: str) -> Dict[str, Any]:
        origin_check = self.broker.check_origin(url)
        if not origin_check["allowed"]:
            return {"ok": False, "blocked": True, "reason": origin_check["reason"]}
        sess = self.sessions.get(session_id)
        if not sess:
            return {"ok": False, "error": "session_not_found"}

        if self.page_fetcher:
            html = self.page_fetcher(url)
        else:
            try:
                from playwright.async_api import async_playwright

                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=True)
                    ctx = await browser.new_context()
                    page = await ctx.new_page()
                    await page.goto(url, timeout=15000)
                    html = await page.content()
                    await browser.close()
            except Exception as exc:
                return {"ok": False, "error": str(exc)}

        sess["url"] = url
        sess["html"] = html
        obs = build_semantic_observation(session_id, url, html)
        sess["observation"] = obs
        return {"ok": True, "url": url, "title": obs.title, "elements_count": len(obs.elements), "injection_flagged": obs.injection_flagged}

    def observe(self, session_id: str) -> Optional[Observation]:
        sess = self.sessions.get(session_id)
        if not sess:
            return None
        if sess["observation"] is None and sess["html"]:
            sess["observation"] = build_semantic_observation(session_id, sess["url"], sess["html"])
        return sess["observation"]

    async def execute_action(self, contract: BrowserActionContract) -> Dict[str, Any]:
        sess = self.sessions.get(contract.session_id)
        if not sess:
            return {"ok": False, "error": "session_not_found"}
        if contract.action == "browser.navigate":
            return await self.navigate(contract.session_id, contract.url or "")

        obs: Optional[Observation] = sess.get("observation")
        if not obs:
            return {"ok": False, "error": "no_observation_available"}

        if not contract.target:
            return {"ok": False, "error": "missing_target"}

        matched = next((e for e in obs.elements if e.element_id == contract.target.element_id), None)
        if not matched:
            return {"ok": False, "error": "stale_or_missing_element"}
        if contract.target.expected_role and matched.role != contract.target.expected_role:
            return {"ok": False, "error": "role_mismatch"}
        if contract.target.expected_label and contract.target.expected_label.lower() not in matched.label.lower():
            return {"ok": False, "error": "label_mismatch"}

        if contract.action == "browser.type":
            sess["form_values"][matched.element_id] = contract.value or ""
            matched.value = contract.value or ""
            return {"ok": True, "action": "browser.type", "element_id": matched.element_id, "value": matched.value}

        if contract.action == "browser.click":
            return {
                "ok": True,
                "action": "browser.click",
                "element_id": matched.element_id,
                "form_state": dict(sess["form_values"]),
            }

        return {"ok": False, "error": f"unsupported_action:{contract.action}"}
