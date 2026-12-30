# Current System Audit

Date: 2026-12-30
Scope: `C:\Users\Lenovo\New folder (14)` (branch `upgrade/enterprise-v2`)
Method: source inspection + live API probes + pytest run. No claims without evidence.

## Executive Summary

- The repo is a working prototype, not a production autonomous company OS.
- Core chat path was broken for real provider responses containing `tool_calls` with null `content`; this was reproduced and fixed in this session.
- The system has one FastAPI control plane, SQLite persistence, a basic HTML dashboard, a partial Next.js dashboard, 22 employee profiles, computer-use/browser scaffolding, scheduler, and upstream adapter metadata.
- Major gaps remain: no real-time live voice (WebRTC/VAD/streaming STT/TTS), no verified AGP sandbox lifecycle, no durable Temporal workflow runtime, duplicate frontend surfaces, limited autonomous execution verification, and no proven end-to-end business side effects.

## Reproduced Defects (evidence)

1. **Executive command returned no usable reply (fixed this session)**
   - Command:
     ```powershell
     $b = @{instruction="hello, what is company status?"; language="en"} | ConvertTo-Json
     Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/executive/command" -Method Post -ContentType "application/json" -Body $b -TimeoutSec 45
     ```
   - Observed before fix: task marked `completed` but model result was `tool_calls` with `"content": null` (no human reply). Model: `st/deepseek-v4.1-flash-free`.
   - Root cause: `services/api/app/main.py` `/v1/executive/command` bypassed CEO coordinator and returned raw model payload; `services/api/app/ceo/brains.py` treated empty content as unavailable without plain-text retry.
   - Fix applied: routed `/v1/executive/command` through `BrainCoordinator.handle()`; added safe content extraction and one plain-text retry.
   - Observed after fix:
     ```json
     {"task":{"status":"completed","assigned_to":"emp-01"},"reply":"Verified revenue: INR 5750.00. Tasks recorded: 176. Pending approvals: 0. Active AI employees: 22. These figures come from live records, not estimates.","deferred":false}
     ```

2. **Server not running at audit time**
   - Command: `Invoke-RestMethod http://127.0.0.1:8000/health` -> `Unable to connect to the remote server`.
   - Impact: UI/API unavailable until started.

3. **Duplicate frontend surfaces**
   - `apps/dashboard/index.html` is served by FastAPI `/`.
   - `apps/dashboard/src/app/*` is a separate Next.js app. No single authoritative frontend.

4. **Prototype autonomy**
   - `computer_use` has real Playwright/browser primitives and tests, but full live desktop/voice/AGP/verified business side effects are not proven.

## 2026-12-30 Increments (verified)

1. **Ambiguous Tamil input returned a deferred generic error instead of a clarification**
   - Reproduction: `POST /v1/ceo/converse` with Tamil nonsense (`இப்ளஂப்ரைகிரம்பல் அிிம்யம்`) while all providers are unavailable returned `clarification_needed=false`, `deferred=true`, and a "models unavailable" reply.
   - Root cause: the unknown-intent branch set `clarification_needed = not deferred`, so provider unavailability suppressed the clarification.
   - Fix: `language.clarification_question` (EN/TA/Tanglish) and a deterministic unknown-intent path in `BrainCoordinator`; no model guess is required.
   - Verification: `test_converse_unknown_asks_clarification_in_tamil` passes; live response contains Tamil script and `clarification_needed=true`.

2. **Planning requests fell through to clarification and then fabricated a task**
   - Reproduction: `POST /v1/executive/command` with `{"instruction":"Plan Q1"}` created no task (unknown intent) and the route synthesized a `completed` task with a new UUID.
   - Fix: added `INTENT_PLAN` with two internal planning tasks and no consequential-action approval gate; removed the synthetic task record and return `task:null` when nothing was created.
   - Verification: `test_all_models_unavailable_defers_task` passes with the mocked deferred gateway, proving the created planning task reaches the deferred path.

3. **SQLite connections stayed open and payments/expenses could not be timestamped**
   - Fix: `DurableStore._connect` is now a closing context manager; `record_payment`/`record_expense` accept explicit timestamps.
   - Verification: 5 target-engine tests pass, including UTC today/this-month scoping and expenses reducing net but not revenue.

4. **Revenue targets were not persisted or exposed**
   - Added `backend/.../finance/targets.py` and `GET/POST /v1/finance/targets`; defaults match the founder's 1000/30000/0/499/5/61/1220 configuration.
   - Verification: API roundtrip test updates to 12345, rejects unknown fields with 422, and restores defaults.

## Baseline Tests

- Command: `python -m pytest -q`
- Result (latest verified run this session): `89 passed` (2026-12-30; includes target-engine and clarification regressions) (PowerShell exit code 1 due Windows asyncio proactor teardown warning on stderr; pytest summary clean).
- Prior background rerun also observed: `80 passed`.
- Interpretation: baseline unit/integration coverage passes; not proof of production readiness or real external integrations.

## Component Classification (high level)

| Component | Status | Evidence |
|---|---|---|
| FastAPI control plane | Partially functional | `/health`, executive command verified after fix |
| HTML dashboard | Partially functional | served at `/`, calls `/v1/ceo/converse` |
| Next.js dashboard | Partial/duplicate | routes exist; not authoritative |
| CEO conversation | Functional (basic) after fix | real reply returned |
| Streaming chat (SSE) | Missing | no streaming endpoint found in main routes |
| Employee chat endpoint | Present | `/v1/employees/{id}/chat` exists; needs live verification |
| Model gateway | Partial | real provider calls observed; keys/env dependent |
| Computer-use browser runtime | Partial/verified primitives | Playwright tests in suite |
| Desktop worker/live takeover UI | Missing/incomplete | no installable worker product |
| AGP sandbox lifecycle | Not implemented/verified | no verified provider adapter |
| Live voice WebRTC/VAD | Not implemented | no realtime voice stack wired |
| Durable workflow (Temporal/PG-backed) | Missing | SQLite + in-process scheduler |
| PostgreSQL migration | Not started | SQLite `aixphonic_memory.db` in use |
| Security/approvals | Partial | basic gates exist; needs hardening |