"""Hybrid Browser Automation Driver (Playwright persistent sessions + semantic DOM engine)."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from aixphonic.computer_use.contracts import BrowserActionContract, Observation
from aixphonic.computer_use.perception.observation_builder import build_semantic_observation
from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker


def _selector_for(element_id: str) -> Optional[str]:
    if not element_id:
        return None
    escaped = element_id.replace("\\", "\\\\").replace('"', '\\"')
    return f'[id="{escaped}"], [name="{escaped}"]'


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
        self._pw: Any = None
        self._browser: Any = None
        self._pages: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # session registry
    # ------------------------------------------------------------------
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

    def close_session(self, session_id: str) -> None:
        page = self._pages.pop(session_id, None)
        if page is not None:
            try:
                import asyncio

                asyncio.get_event_loop().create_task(page.context.close())
            except Exception:
                pass
        self.sessions.pop(session_id, None)

    async def _ensure_browser(self) -> None:
        if self._browser is not None:
            return
        from playwright.async_api import async_playwright

        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(headless=True)

    async def _page_for(self, session_id: str):
        await self._ensure_browser()
        page = self._pages.get(session_id)
        if page is None:
            ctx = await self._browser.new_context()
            page = await ctx.new_page()
            self._pages[session_id] = page
        return page

    async def navigate(self, session_id: str, url: str) -> Dict[str, Any]:
        origin_check = self.broker.check_origin(url)
        if not origin_check["allowed"]:
            return {"ok": False, "blocked": True, "reason": origin_check["reason"]}
        sess = self.sessions.get(session_id)
        if not sess:
            return {"ok": False, "error": "session_not_found"}

        if self.page_fetcher:
            try:
                html = self.page_fetcher(url)
            except Exception as exc:
                return {"ok": False, "error": str(exc)[:200]}
        else:
            try:
                page = await self._page_for(session_id)
                await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                html = await page.content()
            except Exception as exc:
                return {"ok": False, "error": str(exc)[:200]}

        sess["url"] = url
        sess["html"] = html
        obs = build_semantic_observation(session_id, url, html)
        sess["observation"] = obs
        return {
            "ok": True,
            "url": url,
            "title": obs.title,
            "elements_count": len(obs.elements),
            "injection_flagged": obs.injection_flagged,
        }

    def observe(self, session_id: str) -> Optional[Observation]:
        sess = self.sessions.get(session_id)
        if not sess:
            return None
        if sess["observation"] is None and sess["html"]:
            sess["observation"] = build_semantic_observation(session_id, sess["url"], sess["html"])
        return sess["observation"]

    async def refresh_observation(self, session_id: str) -> Optional[Observation]:
        """Re-read the live DOM after a real browser action."""
        sess = self.sessions.get(session_id)
        if not sess:
            return None
        page = self._pages.get(session_id)
        if page is not None:
            try:
                html = await page.content()
                sess["html"] = html
                sess["url"] = page.url
                sess["observation"] = build_semantic_observation(session_id, page.url, html)
            except Exception:
                pass
        return self.observe(session_id)

    def _resolve_target(self, sess: Dict[str, Any], contract: BrowserActionContract):
        obs: Optional[Observation] = sess.get("observation")
        if not obs:
            return None, {"ok": False, "error": "no_observation_available"}
        if not contract.target:
            return None, {"ok": False, "error": "missing_target"}
        matched = next((e for e in obs.elements if e.element_id == contract.target.element_id), None)
        if not matched:
            return None, {"ok": False, "error": "stale_or_missing_element"}
        if contract.target.expected_role and matched.role != contract.target.expected_role:
            return None, {"ok": False, "error": "role_mismatch"}
        if contract.target.expected_label and contract.target.expected_label.lower() not in matched.label.lower():
            return None, {"ok": False, "error": "label_mismatch"}
        return matched, None

    async def execute_action(self, contract: BrowserActionContract) -> Dict[str, Any]:
        sess = self.sessions.get(contract.session_id)
        if not sess:
            return {"ok": False, "error": "session_not_found"}
        if contract.action == "browser.navigate":
            return await self.navigate(contract.session_id, contract.url or "")
        if contract.action == "browser.scroll":
            page = self._pages.get(contract.session_id)
            if page is not None:
                delta = -600 if (contract.value or "down").lower() == "up" else 600
                await page.mouse.wheel(0, delta)
                await self.refresh_observation(contract.session_id)
            return {"ok": True, "action": "browser.scroll", "value": contract.value or "down"}
        if contract.action == "browser.wait":
            page = self._pages.get(contract.session_id)
            if page is not None and contract.value:
                try:
                    await page.wait_for_selector(contract.value, timeout=contract.timeout_ms)
                    await self.refresh_observation(contract.session_id)
                    return {"ok": True, "action": "browser.wait", "value": contract.value}
                except Exception as exc:
                    return {"ok": False, "error": f"wait_timeout:{str(exc)[:120]}"}
            return {"ok": True, "action": "browser.wait", "simulated": True}
        matched, err = self._resolve_target(sess, contract)
        if err:
            return err
        page = self._pages.get(contract.session_id)
        return await self._execute_targeted(contract, sess, matched, page)

    async def _execute_targeted(self, contract: BrowserActionContract, sess: Dict[str, Any], matched: Any, page: Any) -> Dict[str, Any]:
        selector = _selector_for(matched.element_id)
        if contract.action == "browser.type":
            if page is not None and selector:
                await page.fill(selector, contract.value or "", timeout=contract.timeout_ms)
                await self.refresh_observation(contract.session_id)
            sess["form_values"][matched.element_id] = contract.value or ""
            matched.value = contract.value or ""
            return {"ok": True, "action": "browser.type", "element_id": matched.element_id, "value": matched.value, "live": page is not None}
        if contract.action == "browser.click":
            if page is not None and selector:
                await page.click(selector, timeout=contract.timeout_ms)
                await page.wait_for_load_state("domcontentloaded", timeout=contract.timeout_ms)
                await self.refresh_observation(contract.session_id)
            return {"ok": True, "action": "browser.click", "element_id": matched.element_id, "form_state": dict(sess["form_values"]), "live": page is not None}
        if contract.action == "browser.select":
            if page is not None and selector:
                await page.select_option(selector, contract.value or "", timeout=contract.timeout_ms)
                await self.refresh_observation(contract.session_id)
            sess["form_values"][matched.element_id] = contract.value or ""
            return {"ok": True, "action": "browser.select", "element_id": matched.element_id, "value": contract.value or "", "live": page is not None}
        return {"ok": False, "error": f"unsupported_action:{contract.action}"}

    async def screenshot(self, session_id: str, path: str) -> Dict[str, Any]:
        page = self._pages.get(session_id)
        if page is None:
            return {"ok": False, "error": "no_live_browser_page"}
        try:
            await page.screenshot(path=path, full_page=False)
            return {"ok": True, "path": path}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200]}
