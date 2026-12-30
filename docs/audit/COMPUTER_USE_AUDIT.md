# Computer-Use Audit

## Present

- Runtime/contracts: `backend/src/aixphonic/computer_use/runtime.py`, `contracts.py`.
- Planner/runner: `planning/agent_planner.py`, `execution/agent_runner.py`.
- Browser: `browser/playwright_driver.py` (real Playwright sessions).
- Desktop: `desktop/desktop_driver.py`, `windows_uia.py` (gated by `AIXPHONIC_ENABLE_DESKTOP`).
- Workspace FS/terminal: scoped, allowlisted.
- API: create/list/get/action/run/takeover/return-control/playwright-smoke.
- UI: computer-control page + HTML controls.

## Verified

- Playwright/computer-use tests pass in suite.
- Browser driver code uses real Playwright (not mock).

## Gaps

- No live desktop stream product (screenshots only where implemented).
- No installable Windows worker pairing/tray/takeover product.
- No AGP sandbox provider verified.
- No xterm/Monaco/file explorer integrated live workspace.
- Visual grounding depends on unverified vision models; must be gated.
- Human takeover exists conceptually but needs end-to-end lease/reconnect proof.