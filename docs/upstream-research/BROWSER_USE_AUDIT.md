# Browser Use — Source Code Audit

- **Repository:** https://github.com/browser-use/browser-use
- **Commit SHA:** `fb2d8d0d31b2ad1203c291c9f304a53e833d360f`
- **Commit date:** 2026-12-26T17:58:15+01:00
- **License:** MIT (Copyright 2024 Gregor Zunic)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\browser_use`

## Repo shape
Python package `browser_use/`: `agent/` (`service.py` 53 KB with `class Agent`, `loop.py` 88 KB, `judge.py`, `prompt.py`, `views.py`), `browser/` (`browser.py` 73 KB, `local.py` 28 KB), `ax.py`, `tools/service.py`, `domains.py`, `skills/`, `mcp/`, `llm/`. 81 Python files.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Agent loop & planning | `browser_use/agent/service.py`, `loop.py` |
| Browser session management | `browser_use/browser/browser.py`, `local.py` |
| Accessibility/DOM extraction | `browser_use/ax.py`, `domains.py` |
| Semantic element actions | tool layer `browser_use/tools/service.py` |
| LLM provider adapters | `browser_use/llm/` |
| Judge/verification | `browser_use/agent/judge.py` |

## Dependencies / platforms
Python 3.11+, Playwright/Chromium, LLM with tool calling or vision. Works on Windows/Linux/macOS.

## Reuse verdict
Aixphonic already runs a real persistent Playwright driver (`backend/src/aixphonic/computer_use/browser/playwright_driver.py`) with isolated contexts, DOM extraction, re-observation after state changes, and injection scanning. Browser Use is recorded as the semantic adapter reference; we did not import its full agent loop because it would duplicate the central runtime and model gateway. Browser-side functions stay behind Aixphonic's permission broker and origin allowlist.

## Security notes
External page text treated as untrusted; injection scanner runs on observations; localhost blocked unless test mode enabled; CAPTCHA/MFA not bypassed.
