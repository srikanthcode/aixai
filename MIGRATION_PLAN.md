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
