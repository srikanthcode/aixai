# Existing System Audit — Aixphonic AI Company OS

**Audit Date:** 2026-12-28  
**Baseline Test Run:** `python -m pytest tests -v` -> **47 / 47 passed in 3.54s**  
**UI Dependency Check:** No Ant Design (`antd`) packages present in `apps/dashboard/package.json`.  

## Module Classification

| Module / Path | Classification | Findings & Action Plan |
| :--- | :--- | :--- |
| `services/api/app/main.py` | **Functional** | Core FastAPI routes (`/health`, `/v1/ceo/converse`, `/v1/models/verify`, `/v1/scheduler`, `/v1/webhooks/razorpay`, `/v1/worker/opencode`). Keep compatible during migration to `backend/src/aixphonic/`. |
| `services/api/app/ceo/` (`brains.py`, `conversation.py`, `intent.py`, `language.py`) | **Functional** | Three-Brain AI CEO with Tamil/English/Tanglish detection and SQLite conversation history. Consolidate into `backend/src/aixphonic/executive/`. |
| `services/api/app/capabilities/verifier.py` | **Functional** | Real capability verification separating advertised vs verified status without fabricating results. Consolidate into `backend/src/aixphonic/model_gateway/evaluation/`. |
| `services/api/app/scheduler/` (`engine.py`, `jobs.py`) | **Functional** | Event-driven scheduler with deterministic jobs and snapshot-gated strategic review. Consolidate into `backend/src/aixphonic/runtime/scheduling/`. |
| `services/api/app/gateway.py` | **Functional** | 3-provider, 12-endpoint Model Gateway with `CircuitBreaker`. Enhance with retry budgets, token/cost tracking, and consolidate into `backend/src/aixphonic/model_gateway/`. |
| `services/api/app/memory.py` | **Functional** | SQLite-backed `ExecutiveMemory`. Extend with provenance, retention, and hybrid search under `backend/src/aixphonic/memory/`. |
| `services/api/app/employees.py` vs `agents/agent_registry.py` | **Duplicate implementation** | Both define the 22 AI employees. Consolidate into `backend/src/aixphonic/agents/registry.py` as single source of truth. |
| `services/ai-ceo/`, `services/model-gateway/`, `services/voice-engine/`, `services/memory-engine/`, `services/strategic-engine/`, `services/revenue-engine/`, `services/agent-orchestrator/`, `services/scheduler/` | **Duplicate / Requires migration** | Hyphenated folder names are invalid Python package names and mostly contain scaffold stubs duplicating `services/api/app/`. Consolidate into `backend/src/aixphonic/` using valid underscore package names. |
| `services/worker/instabox_worker.py` & `workers/instabox-worker/` | **Functional / Duplicate** | Real InstaBox wake-up + SSH OpenCode execution. Consolidate cleanly into `workers/instabox_worker/`. |
| `engines/product-discovery/opportunity_scoring.py` & `engines/product-factory/product_pipeline.py` | **Partially functional** | Valid scoring and quality gate logic; hyphenated directories prevent standard Python imports. Migrate into `backend/src/aixphonic/domains/`. |
| `security/protection/prompt_injection.py` & `security/secrets/secret_redaction.py` | **Functional** | Real pattern-based prompt-injection quarantine and secret redaction. Move/expose via `backend/src/aixphonic/security/`. |
| `services/api/app/main.py` Razorpay float & in-memory `STATE["tasks"]` | **Requires migration** | Uses `float` for `verified_revenue_inr` and volatile in-memory `STATE["tasks"]`. Upgrade to integer paise / `Decimal` arithmetic and SQLite/PostgreSQL transactional outbox persistence. |
| `integrations/*` | **Mock / Stub implementation** | Currently contain docstring stubs. Implement real HTTP adapter contracts, credential checks, and test-connection endpoints. |
| `apps/dashboard/` | **Partially functional** | Has Next.js shell + `index.html` fallback, but lacks multi-route enterprise workspace (`overview`, `executive`, `employees`, `organization`, `workflows`, `engineering`, `crm`, `finance`, `models`, `integrations`, `approvals`, `security`, `settings`), theme persistence, and command palette (`Ctrl+K`). |
| `protocols/mcp/` | **Missing** | Needs MCP-compatible tool contracts, schemas, permission checks, and audit logging. |

## Identified Security & Architecture Risks
1. **Volatile Task State:** `STATE["tasks"]` resets when the backend restarts; must persist to DB with outbox events.
2. **Float Currency Arithmetic:** `verified_revenue_inr` uses IEEE-754 `float`; must use integer minor units (paise) / `Decimal`.
3. **Hyphenated Python Directories:** `agent-orchestrator`, `product-factory`, `model-gateway`, `browser-worker` cannot be imported cleanly via standard Python `import`.
4. **Missing Integration Status Validation:** External integrations need explicit `not_configured` / `connected` / `error` status without exposing stored secrets.
