# Unified Requirements Traceability Matrix

Legend: `done` = verified in this session, `partial` = exists but incomplete/unproven, `missing` = not implemented, `blocked` = needs external credential/infra/interface verification.

| ID | Requirement (merged) | Status | Evidence | Next action / blocker |
|---|---|---|---|---|
| R-001 | Repo audit + classify components | done | `docs/audit/*` | expand with per-file inventory |
| R-002 | Reproduce reported chat defect | done | executive command returned tool_calls/null content before fix (captured) | keep regression test |
| R-003 | Fix broken chat response path | done | `/v1/executive/command` now returns real reply after fix | add SSE + frontend wiring |
| R-004 | CEO sends real responses | partial | real reply verified; SSE stream endpoint verified | add capability probe + full streaming token pass-through |
| R-005 | Employee chat works | partial | endpoint exists; not live-probed this slice | probe + UI test |
| R-006 | Model fallback works | partial | gateway has fallback; tests pass | live provider failure test |
| R-007 | Conversation history persists | partial | store exists | restart/replay proof |
| R-008 | Streaming responses (SSE/WebSocket) | missing | no SSE endpoint | implement `/v1/ceo/converse/stream` |
| R-009 | Unified normalized event protocol | missing | ad hoc payloads | define event schema |
| R-010 | Next.js authoritative frontend | missing | both HTML + Next.js exist | migration plan |
| R-011 | Professional UI/IA redesign | missing | prototype UI | build design system + shell |
| R-012 | Executive dashboard real data | partial | HTML uses APIs | verify all cards |
| R-013 | Employee workspace (chat/tasks/activity/skills/memory) | partial | page exists | wire real data/actions |
| R-014 | Task/objective becomes executable | partial | task creation exists | single state machine + verification |
| R-015 | Employees use real tools | partial | computer_use/tools exist | role-capable tool execution evidence |
| R-016 | Independent verification before completion | partial | some checks exist | enforce for all task types |
| R-017 | Durable workflow/checkpoints/recovery | missing | in-process/SQLite | Temporal or PG-backed runtime |
| R-018 | Live browser works | partial | Playwright smoke/test primitives | live UI stream proof |
| R-019 | Desktop worker works | missing | gated adapter only | Windows worker product |
| R-020 | Terminal/files work | partial | scoped FS/terminal endpoints exist | UI integration + auth |
| R-021 | Human takeover/emergency stop | partial | endpoints exist | end-to-end lease test |
| R-022 | Engineering Studio real | missing | page scaffold | OpenCode/OpenHands workspace |
| R-023 | Workflow Studio executes workflows | missing | no real executor UI | runtime + UI |
| R-024 | CRM/marketing/products/finance real | partial | endpoints exist | evidence-based flows |
| R-025 | PostgreSQL migration | missing | SQLite in use | Alembic + migration tests |
| R-026 | Security hardening/RBAC/secrets | partial | basic modules exist | enforce centrally |
| R-027 | Live integration tests | missing | mostly local/unit | run with real services |
| R-028 | Deployment/recovery verified | missing | no prod proof | runbooks + staging proof |
| R-029 | Live voice (WebRTC/VAD/STT/TTS, Tamil/English, interrupt, switching) | missing | no stack wired | blocked by provider/infra selection & impl |
| R-030 | AGP sandbox verified lifecycle | blocked | no verified AGP interface in repo | discover actual AGP auth/API/UI; report blocker |
| R-031 | Safe sandbox cleanup gates | missing | no implementation | implement manifest/checksum/export/verify gates |
| R-032 | Autonomous CEO continuous event-driven loop | partial | scheduler/CEO exist | durable event triggers + budgets |
| R-033 | Autonomous business cycles/revenue targets | partial | autonomous cycle + verified ledger; targets endpoint added 2026-12-30 (`/v1/finance/targets`) | close the loop: schedule corrective actions and measure experiments |
| R-037 | Tamil clarification for ambiguous input | done | `language.clarification_question`; unknown intent returns a Tamil/mixed/English clarification with `clarification_needed=true` (test passes) | none |
| R-038 | Planning intent without approval side effects | done | `INTENT_PLAN` creates two internal planning tasks; no approval gate; executes and defers on provider outage | add plan templates per department |
| R-039 | No fabricated task records | done | `/v1/executive/command` returns `task:null` when no task was created; synthetic completed task removed | audit all routes for synthesized records |
| R-040 | SQLite connection lifecycle and timestamped records | done | `DurableStore._connect` closes every connection; payment/expense timestamps injectable for period tests | apply same pattern to other stores |
| R-043 | Free OpenAI-compatible provider: discovery, explicit routing, chain control, local key handling | done | `gateway.freeai` + `discover_models`; `/v1/models/discover`, `/v1/models/freeai`, `/v1/models/chain`; live discovery returned 8 IDs; live chat `auto/chat:free` -> `OK` (512 tokens); 4 tests; 100 total | verify capabilities for all IDs; optionally make freeai primary |
| R-044 | Configured-provider failure/fallback honesty | partial | missing-key deferral test passes; no forced 401/429/5xx simulation | add fault-injection test for 401/429/5xx and fallback chain |
| R-042 | Revenue-gap corrective task (internal, idempotent, no side effects) | done | `AutonomousCompanyEngine.ensure_revenue_corrective_action`; `/v1/finance/targets/act`; cycle summary includes `corrective_task`; 5 tests (creation, idempotency, on-target, emergency stop, execution/deferral) | add follow-up task if the first task completes while the gap remains |
| R-041 | Revenue targets + verified period variance | done | `backend/.../finance/targets.py`; defaults match founder numbers (1000/30000/0/499/5/61/1220); tests cover periods, expenses, updates, validation | add target history and refund modeling |
| R-034 | Upstream adapter real integration | partial | metadata/probes | live capability tests per adapter |
| R-035 | Observability/correlation IDs | missing | basic logs only | structured tracing/metrics |
| R-036 | Docs/runbooks/STATUS honesty | done (initial) | audit docs + STATUS update | keep updating per slice |