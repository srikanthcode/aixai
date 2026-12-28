"""Playwright browser worker with zero-trust URL and untrusted-content guards."""
from typing import Any, Dict
from urllib.parse import urlparse
from security.protection.prompt_injection import inspect_untrusted_text


class BrowserWorker:
    """Executes authorized browser navigation and marks fetched content as untrusted data."""

    def validate_url(self, url: str) -> bool:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return False
        host = (parsed.hostname or "").lower()
        if host in {"localhost", "127.0.0.1", "0.0.0.0", "169.254.169.254"}:
            return False
        return bool(host)

    async def fetch_page_summary(self, url: str) -> Dict[str, Any]:
        if not self.validate_url(url):
            return {"ok": False, "error": "blocked_url_policy"}
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return {"ok": False, "error": "playwright_not_installed"}

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, timeout=20000)
            title = await page.title()
            body_text = (await page.inner_text("body"))[:4000]
            await browser.close()

        guard = inspect_untrusted_text(body_text)
        return {
            "ok": True,
            "url": url,
            "title": title,
            "untrusted_content": True,
            "security_scan": guard,
            "excerpt": body_text[:1000] if guard["safe"] else "[QUARANTINED_POTENTIAL_INJECTION]",
        }
