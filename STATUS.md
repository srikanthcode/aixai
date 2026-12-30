# Aixphonic AI Company OS — Implementation Status

- **Company:** Aixphonic
- **Founder & CEO:** Srikanth
- **Branch:** `upgrade/enterprise-v2` (rollback baseline on `main`)
- **Tests (verified):** `100 passed` (`python -m pytest -q`, 2026-12-30; see per-section evidence below)

## Production Fixes & Completed Milestones
- [x] **Gateway Reliability (`services/api/app/gateway.py`):** `.env` loading, trailing-slash normalization, fail-fast provider circuit breaker on `401/403` (zero cascading failures), bounded transient retries (`429/5xx`), per-model latency/token/error metrics, runtime provider config API (`/v1/models/health`, `/v1/models/provider`).
- [x] **Non-Blocking InstaBox + OpenCode Worker (`services/worker/instabox_worker.py`):** Async `asyncio.to_thread()` SSH execution (never blocks FastAPI loop), single concurrent build lock, removed hardcoded SSH credential default, honest `missing_env:INSTABOX_SSH_USER` reporting.
- [x] **Durable SQLite Persistence (`backend/src/aixphonic/persistence/outbox.py`):** Restores `emergency_stop`, `tasks`, `payments`, `expenses`, `products`, `crm_leads`, `campaigns`, `autonomous_cycles`, `approvals`, `audit_logs`, `outbox_events`, and `computer_sessions` across server restarts.
- [x] **24/7 Autonomous Company Engine (`backend/src/aixphonic/domains/company/autonomous_os.py`):**
  - Product Discovery & Factory with strict `build_verified && tests_passed` quality gate.
  - CRM Leads with explicit `consent_email` & `opted_out` suppression.
  - Honest Email/Community Campaign Dispatcher (real SMTP when configured; outbox queue when credentials are missing — zero fabricated "sent" counts).
  - Autonomous Task Executor + Scheduled 24/7 Cycle (`autonomous_company_cycle`).
- [x] **Voice Emergency Stop Fix (`services/api/app/ceo/brains.py`):** Spoken/typed emergency stop commands now activate and persist `emergency_stop=True` immediately.
- [x] **Production Razorpay Security:** Fails closed (`503`) if `APP_ENV=production` and `RAZORPAY_WEBHOOK_SECRET` is unset; exact integer-paise arithmetic.
- [x] **Complete Local Dashboard (`apps/dashboard/index.html`) + Next.js Routes (`apps/dashboard/src/app/(workspace)/*`):** All 10 interactive panels on `http://127.0.0.1:8000/` (zero fake metrics, Tamil+English STT/TTS voice, Playwright Chromium test button, Policy toggles, Run Autonomous Cycle button) + all 9 Next.js workspace routes created (zero 404s).
- [x] **Local Launcher:** `scripts/start_local.ps1`

## Workforce Intelligence & Full Computer Control (Latest)
- [x] **Human-like AI Employee Persona Engine (`backend/src/aixphonic/agents/persona.py`):** 22 distinct professional profiles (role, personality, speech style, greeting), deterministic human-voice replies bound to live records, memory-aware conversation, no fabricated metrics.
- [x] **Employee Chat Service (`backend/src/aixphonic/domains/employees/employee_chat.py`):** `POST /v1/employees/{id}/chat`, `GET /v1/employees/{id}/profile` — natural conversation in Tamil/English/mixed, model-backed with fallback, social fast-path, and work instructions converted into real persisted tasks assigned to that employee.
- [x] **Closed-Loop Agent Runner (`backend/src/aixphonic/computer_use/execution/agent_runner.py`):** Observe -> Plan (model JSON) -> Authorize -> Execute -> Verify -> Checkpoint, bounded step budget, emergency-stop and human-takeover aware, deterministic offline fallback planner.
- [x] **Real Persistent Playwright Browser Control (`backend/src/aixphonic/computer_use/browser/playwright_driver.py`):** each session gets an isolated persistent Chromium context; real DOM navigate/type/click/select/scroll/wait/screenshot with fresh re-observation after state changes (verified live: title changes on real click).
- [x] **Scoped Filesystem + Terminal + Desktop Adapters:** `backend/src/aixphonic/computer_use/filesystem/scoped_filesystem.py` (workspace-confined read/write), existing allowlisted terminal executor, optional PyAutoGUI desktop driver behind `AIXPHONIC_ENABLE_DESKTOP=1`.
- [x] **Workforce API Router (`services/api/app/workforce.py`):** `POST /v1/computer-use/sessions/{id}/run`, employee profile/chat, `GET/POST /v1/workspace/file`, `GET /v1/workspace/files`, `POST /v1/workspace/terminal` with audit logging and emergency-stop gates.
- [x] **Tests:** 68/68 pytest tests passing (62 baseline + 6 new workforce/computer-use/real-Playwright acceptance tests).

## Dashboard Wiring (Latest)
- [x] **Employees Workspace (`apps/dashboard/src/features` -> `components/EmployeeChat.tsx`, `(workspace)/employees/page.tsx`):** employee selector + live profile + human-like chat UI with quick prompts, task-action metadata, and error states.
- [x] **Computer Control Center (`(workspace)/computer-control/page.tsx`):** employee owner, objective examples, "Start & Run Objective", per-session "Run Objective", live run result panel with verified/status/model/steps and per-action success/failure.
- [x] **FastAPI-served dashboard (`apps/dashboard/index.html`):** added employee chat card with profile/chat endpoints and "Start & Run Objective" + per-session "Run AI" controls.
- [x] **API client (`apps/dashboard/src/lib/api.ts`):** parses FastAPI `detail` error messages.
## Universal Super-Agent Spec - Verified Increment (2026-12-29)

Scope: incremental vertical slice only. No fake integrations, no mock computer controls, no copied upstream source.

### Upstream research (verified)
- [x] 10 upstream repos cloned shallowly in isolated workspace `C:\Users\Lenovo\AppData\Local\Temp\opencode\aixphonic-upstream`.
- [x] Commit SHAs recorded and match adapter metadata/docs:
  - AppuBot `7ed107c0` (Apache-2.0), OpenClaw `2add5b62` (MIT), Hermes Agent `8b3b8e95` (MIT), Bytebot `3d37894c` (Apache-2.0), Agent S `2398522c` (Apache-2.0), Microsoft UFO `eae3c0a8` (MIT), Cua `6071186c` (MIT), Browser Use `fb2d8d0d` (MIT), OpenAdapt `0ebff6e8` (MIT), OpenHands `0451ea0a` (MIT).
- [x] Audit/matrix docs present: `docs/upstream-research/*_AUDIT.md`, `CAPABILITY_MATRIX.md`, `DEPENDENCY_MATRIX.md`, `LICENSE_MATRIX.md`, `INTEGRATION_STRATEGY.md`.
- [x] Compliance artifacts present: `THIRD_PARTY_NOTICES.md`, `docs/OPEN_SOURCE_COMPLIANCE.md`, `docs/SOFTWARE_BILL_OF_MATERIALS.json`, root `LICENSE`.

### Integrated foundation (verified)
- [x] Upstream adapter packages exist for all 10 projects and probe with audited metadata (`tests/test_upstream_adapters.py`).
- [x] Capability registry + platform/intelligence routes wired (`configs/capabilities/capability_registry.yaml`, `services/api/app/platform.py`, `services/api/app/intelligence.py`).
- [x] Unified tool registry, autonomy enforcer, scoped workspace FS/terminal, Playwright browser sessions, Windows UIA window listing adapter, objective engine, layered memory, skill registry, demonstration recorder present and tested.

### Pending / blocked / not claimed
- [ ] Full native Windows Desktop Worker (Electron/UIA service, tray, live stream, signed installer) - not built/verified.
- [ ] Linux cloud desktop worker with Xvfb/XFCE/noVNC on actual InstaBox runtime - blocked until InstaBox display/process/network support is verified.
- [ ] Real Bytebot/Cua/Agent-S/UFO/OpenHands runtime integrations - adapters/metadata only; no running upstream services, no benchmark wins claimed.
- [ ] Visual grounding with a verified vision-capable model - not verified; text-only models are not used for screenshot grounding.
- [ ] Teach-a-task UI + end-to-end recording/replay against real desktop apps - backend primitives only.
- [ ] Full multi-agent parallel VM scheduling/resource measurement on 8 GB InstaBox - not measured.
- [ ] End-to-end business workflows (ProRouter SEO/GitHub/marketing) with real external side effects - not executed; requires authorized credentials and human approvals.
- [ ] Independent benchmark suite comparing Aixphonic vs individual upstream projects - not run.

## 2026-12-30 Revenue Targets, Clarification Fixes, and Core Hardening (this session)

- [x] **Tamil clarification defect fixed (`services/api/app/ceo/language.py`, `brains.py`):** ambiguous input now returns a concrete clarification in the founder's language (EN/TA/Tanglish) with `clarification_needed=true` instead of a deferred generic error. Added `CL` alias and deterministic unknown-intent path. Test `test_converse_unknown_asks_clarification_in_tamil` passes.
- [x] **Planning intent without approval side effects (`services/api/app/ceo/intent.py`, `brains.py`):** `INTENT_PLAN` creates context-gathering + execution-plan tasks and does not require the consequential-action approval gate. `Plan Q1` now produces real planning tasks.
- [x] **Removed fabricated task record (`services/api/app/main.py`):** `/v1/executive/command` no longer synthesizes a completed task when no task was created; it returns `task:null` and the clarification/reply. This closes a real "completed without execution" path.
- [x] **Revenue target engine (`backend/src/aixphonic/domains/finance/targets.py`):** founder-owned targets (daily 1000, monthly 30000, budget 0, ARPU 499, conversion 5%, 61 customers, 1220 visitors) with UTC today/this-month variance computed from verified payments and recorded expenses. Customer math and evidence-based corrective actions are returned; pipeline/quotes are never counted as revenue. Tests cover zero revenue, period scoping, expenses not counting as revenue, persistence, and validation.
- [x] **Target API (`services/api/app/main.py`):** `GET/POST /v1/finance/targets`; unknown fields rejected with 422 via Pydantic `extra="forbid"`; updates persist in company settings and audit-logged.
- [x] **Finance dashboard (`apps/dashboard/src/app/(workspace)/finance/page.tsx`):** live target/variance/corrective-action UI with loading, error, empty, retry, and honest estimate labeling.
- [x] **Durable store hardening (`backend/src/aixphonic/persistence/outbox.py`):** `_connect` now closes every SQLite connection (fixes Windows file-lock/teardown errors and leaks); `record_payment`/`record_expense` accept explicit timestamps for deterministic period tests.
- [x] **Tests:** 89 passed total, including 6 new revenue-target tests (5 unit + 1 API roundtrip/validation).

- [x] **Revenue-gap corrective action loop (`AutonomousCompanyEngine`):** when verified monthly revenue is below target, the engine creates one internal Sales research task per UTC month with the real gap, target, ARPU/conversion/customer math, source requirements, and explicit no-fabrication/no-outreach/no-spend constraints. Idempotent per month via a company-settings marker, emergency-stop aware, no external side effects, and the created task executes through the normal task runtime (honestly defers when all providers are unavailable). Added `POST /v1/finance/targets/act` and wired the action into `run_autonomous_cycle` (`corrective_task` in the cycle summary).
- [x] **Finance dashboard action:** the Finance page now queues the corrective task with `POST /v1/finance/targets/act`, shows the task id or reason, and refreshes the variance/action view.
- [x] **Robustness:** employee execution now tolerates missing `fallback_chain` via a safe default.
- [x] **Tests:** 95 passed total, including 5 corrective-action tests (creation, monthly idempotency, on-target suppression, emergency-stop suppression, execution/deferral) and 2 target-API endpoint tests.

## 2026-12-30 Free OpenAI-compatible Provider (freeai)

- [x] **Founder-provided freeai key configured locally** in the gitignored `.env` as `FREEAI_API_KEY` (never committed, never printed). `FREEAI_BASE_URL=https://www.freeai.com/api/v1` and `FREEAI_MODELS` set to the discovered IDs. `tests/conftest.py` clears provider keys during pytest so the suite stays hermetic and does not make live paid/free provider calls.
- [x] **Gateway provider + routing (`services/api/app/gateway.py`):** added a named `freeai` provider (key alias from `FREEAI_API_KEY`/`FALLBACK_API_KEY`), `FREEAI_MODELS` explicit routing, and `discover_models()` against OpenAI-compatible `/models`. Models listed in `FREEAI_MODELS` or prefixed `freeai/` route to `freeai`; all other non-Astra/SuperToken models still use the free fallback gateway.
- [x] **API surface:** `GET /v1/models/discover?provider=freeai`, `GET /v1/models/freeai`, `GET /v1/models/chain`, and `POST /v1/models/chain` (executive/strategic; updates the live lists and persists `model_chain_executive`/`model_chain_strategic`).
- [x] **Verified live:** discovery returned 8 model IDs (`auto/coding:free`, `auto/chat:free`, `auto/reasoning:free`, `cheaperinference/nemotron-3.5-lightning-free`, `cheaperinference/glyph-cluster`, `cheaperinference/beam-contributor`, `cheaperinference/flint-v1.1`, `cheaperinference/toolcall`). A real chat via `auto/chat:free` returned `PROVIDER=freeai`, `MODEL=auto/chat:free`, `CONTENT=OK` with `max_tokens=512`.
- [x] **Real-world gotcha documented:** with `max_tokens=16`, the reasoning model spent the whole budget on `reasoning` and returned empty content; 512 tokens produced the answer. The gateway should not treat empty content as a provider failure without checking reasoning/finish reason.
- [x] **Tests:** 100 passed, including 4 new freeai tests (discovery, routing, missing-key honesty, chain update/restore), an updated scheduler provider-health expectation for the new `freeai` provider, and an order-independent webhook test (unique event ID instead of a fixed one that collided across runs).

### Verified commands
```
python -m pytest tests/test_freeai_provider.py -q   # 4 passed
python -m pytest -q                                 # 100 passed
```

### Remaining / honest limits
- The `/models` endpoint exposed 8 IDs, not 4; all 8 are configured for routing. Prune `FREEAI_MODELS` or the chain if only four should be used.
- Only `auto/chat:free` was chat-verified. Tool-calling, vision, structured output, and rate limits for the other IDs are not verified.
- freeai is currently a fallback/configured provider; the executive/strategic chains still prefer Astra/SuperToken. Use `POST /v1/models/chain` to make freeai primary if desired.
- The key is local-only. Rotate it if it is ever exposed; do not commit `.env`.

### Verified commands
```
python -m pytest tests/test_revenue_targets.py -q        # 5 passed
python -m pytest tests/test_revenue_targets_api.py -q    # 1 passed
python -m pytest -q                                      # 89 passed
```

### Remaining blockers (not claimed)
- No live voice WebRTC/VAD/streaming STT/TTS stack; no verified AGP sandbox interface/lifecycle; no durable Temporal/PostgreSQL workflow runtime; duplicate frontends unresolved; auth/RBAC/secrets hardening incomplete; no real end-to-end external side effects (GitHub/deploy/payments) executed without credentials and approvals.

## Phase 0/1 Vertical Slice (2026-12-30, this session)

- [x] Reproduced broken chat: `/v1/executive/command` returned `content:null` + `tool_calls` while task marked completed (real provider response captured).
- [x] Fixed chat path: `services/api/app/ceo/brains.py` extracts content safely + one plain-text retry; `services/api/app/main.py` routes `/v1/executive/command` through CEO coordinator and returns `reply`.
- [x] Added SSE chat stream: `POST /v1/ceo/converse/stream` (normalized events: conversation.started/message.accepted/intent.detected/response.delta/response.completed/response.failed). Verified live with curl + test `test_ceo_converse_stream_returns_sse_events`.
- [x] Wired `apps/dashboard/index.html` sendCeo() to consume SSE stream with fallback to POST /v1/ceo/converse.
- [x] Live verification after fix: `POST /v1/executive/command` returned real status reply (`Verified revenue: INR 5750.00...`, `deferred:false`).
- [x] Fixed gateway regression discovered by tests: `services/api/app/gateway.py` now returns deferred result when all models unavailable (was returning `None`).
- [x] Created audit docs: `docs/audit/CURRENT_SYSTEM_AUDIT.md`, `FRONTEND_AUDIT.md`, `BACKEND_AUDIT.md`, `MODEL_GATEWAY_AUDIT.md`, `AGENT_EXECUTION_AUDIT.md`, `COMPUTER_USE_AUDIT.md`, `UPSTREAM_INTEGRATION_AUDIT.md`, `SECURITY_AUDIT.md`, `MIGRATION_PLAN.md`, `REQUIREMENTS_TRACEABILITY_MATRIX.md`.
- [ ] Remaining blockers (not claimed): no live voice WebRTC/VAD/STT/TTS, no verified AGP sandbox interface/lifecycle, no durable Temporal/PG workflow runtime, duplicate frontends unresolved, no real end-to-end business side effects, auth/RBAC/secrets hardening incomplete.
