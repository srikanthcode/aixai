# Frontend Audit

## Surfaces

1. **FastAPI-served dashboard** - `apps/dashboard/index.html`
   - Served by `GET /` in `services/api/app/main.py`.
   - Uses fetch calls to `/v1/*` endpoints (health, finance, employees, tasks, products, CRM, campaigns, models, scheduler, CEO converse, memory, outbox, audit, approvals, worker, computer-use sessions).
   - Chat uses `POST /v1/ceo/converse` and renders `r.reply`.
   - Pros: connected to real backend. Cons: single-file prototype UI, limited error/streaming UX, no professional IA.

2. **Next.js dashboard** - `apps/dashboard/src/app/*`
   - Routes present: overview + workspace pages (executive, employees, computer-control, models, engineering, finance, integrations, approvals, security).
   - Components: `AppShell.tsx`, `EmployeeChat.tsx`, `lib/api.ts`.
   - Status: partial duplicate; not the authoritative production frontend.

3. **Mobile scaffold** - `apps/mobile/lib/*`
   - Scaffold only.

## Defects / Gaps

- Two frontends; no authoritative selection.
- No streaming chat UI (SSE/WebSocket token stream).
- No live voice UI/transport.
- No global live execution event feed with replay.
- No verified desktop live stream/human takeover product UX.
- Missing production design system, command palette, responsive QA evidence.
- Many controls depend on backend availability but need clearer loading/empty/error states.

## Required Direction (merged)

- Make Next.js the primary frontend.
- Keep FastAPI as control plane.
- Preserve legacy HTML only during migration; remove after parity.
- Implement normalized event protocol and real-time updates.