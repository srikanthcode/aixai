# Aixphonic Enterprise Upgrade — Migration Plan

**Migration Branch:** `upgrade/enterprise-v2`  
**Rollback Baseline:** `main` (47/47 pytest tests passing)

## Phases
1. **Baseline & Audit (Done):** Git baseline committed on `main`; `docs/EXISTING_SYSTEM_AUDIT.md` created.
2. **Authoritative Backend Package (`backend/src/aixphonic/`):**
   - Valid Python underscore package structure (`api/`, `executive/`, `agents/`, `model_gateway/`, `runtime/`, `memory/`, `domains/`, `tools/mcp/`, `security/`, `persistence/`, `observability/`).
   - Single source of truth for all 22 AI employees (`backend/src/aixphonic/agents/registry.py`).
   - Exact `Decimal` / integer paise financial ledger (`backend/src/aixphonic/domains/finance/ledger.py`) + durable SQLite/PostgreSQL task & outbox persistence (`backend/src/aixphonic/persistence/outbox.py`).
   - MCP-compatible tool registry & executor (`backend/src/aixphonic/tools/mcp/server.py`) enforcing emergency stop, permissions, and audit logging.
   - Integration Center manager (`backend/src/aixphonic/integrations/manager.py`) reporting real configuration/health without exposing raw secrets.
   - Backwards-compatible shims in `services/api/app/` so existing entrypoints and all 47 existing tests remain 100% green.
3. **Enterprise Next.js Founder Control Center (`apps/dashboard/`):**
   - Linear/Vercel/GitHub-inspired design system (light + dark themes, persistent theme state, collapsible sidebar, breadcrumb header, `Ctrl+K` command palette).
   - Dedicated workspace pages for `overview`, `executive`, `employees`, `organization`, `workflows`, `engineering`, `crm`, `finance`, `models`, `integrations`, `approvals`, `security`, and `settings`.
   - Zero fake metrics: all KPIs and tables pull live from the FastAPI control plane.
4. **Verification:**
   - Full `pytest` suite covering baseline 47 tests + new tests for Decimal finance ledger, durable outbox, MCP tool execution/RBAC, integration redaction, and API routes.
   - Next.js TypeScript check / production build (`npm run build` if dependencies are installed, or `tsc --noEmit`).

## Phase 14 — Upstream Audit & Unified Intelligence Foundation (current)
1. **Upstream research workspace:** cloned all 10 repositories into `%TEMP%\opencode\aixphonic-upstream`; recorded exact commit SHAs, licenses, dependencies and source findings under `docs/upstream-research/`.
2. **New independent modules (no upstream code vendored):**
   - `backend/src/aixphonic/tools/unified_registry.py` — typed tool gate with permissions, risk, timeout, retry, verification, audit.
   - `backend/src/aixphonic/runtime/execution_router.py` — 9-mode reliability-ordered execution selector.
   - `backend/src/aixphonic/runtime/worker_manager.py` — resource-aware pool, one heavy slot default, leases/heartbeats.
   - `backend/src/aixphonic/security/credential_broker.py` — AES-GCM encrypted credential broker, scoped access, revocation, audit.
   - `backend/src/aixphonic/memory/layers.py` — 6-layer provenance memory with scope, retention, secret rejection.
   - `backend/src/aixphonic/learning/skill_registry.py` — versioned approval-gated skills + experience learning engine.
   - `backend/src/aixphonic/learning/demonstrations.py` — bounded, redacted Teach-a-Task recorder/compiler.
   - `backend/src/aixphonic/intelligence/objective_engine.py` — structured hierarchical task state with bounded replans.
   - `backend/src/aixphonic/intelligence/capability_registry.py` + `configs/capabilities/capability_registry.yaml`.
   - `backend/src/aixphonic/computer_use/desktop/windows_uia.py` — live Windows UIA enumeration adapter.
   - `upstream_adapters/*` — 10 adapter packages + shared contract.
3. **Control plane wiring:** `services/api/app/intelligence.py` included in `main.py`; existing routes, scheduler, gateway, store untouched. New memory routes namespaced `/v1/intelligence/memory/*` to avoid collision with legacy `/v1/memory/*`.
4. **Honest blockers retained:** no Docker locally, no provider API keys, no verified vision model, no InstaBox SSH credentials, no GitHub token/ProRouter analytics access. These remain `blocked` in `docs/ACCEPTANCE_RESULTS.json`, never simulated.

### Remaining roadmap (not yet implemented)
- Live model-backed hierarchical planning and multi-model verification against configured provider keys (Phase 9–10 execution).
- Autonomous software engineering via OpenCode/InstaBox when credentials/worker available.
- Dashboard panels surfacing the new endpoints (current dashboard untouched).
- Container/VM environment provisioning adapter behind Bytebot/Cua when Docker/QEMU available.
- Durable workflow leases/outbox completion on the existing SQLite store for distributed workers.
