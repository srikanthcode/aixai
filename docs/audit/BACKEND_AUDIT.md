# Backend Audit

## Entry

- FastAPI app: `services/api/app/main.py` (`uvicorn services.api.app.main:app --host 127.0.0.1 --port 8000`)
- Routers: workforce, platform, intelligence; scheduler; CEO; gateway; capabilities.

## Key Routes (observed)

- Health/company: `/health`, `/`, `/v1/company/*`
- CEO: `/v1/executive/command`, `/v1/ceo/converse`, `/v1/ceo/conversations/{id}`, `/v1/ceo/strategy`
- Employees/tasks: `/v1/employees*`, `/v1/tasks*`
- Computer use: `/v1/computer-use/sessions*`, run/action/takeover/return-control/playwright-smoke
- Workspace: `/v1/workspace/files|file|terminal`
- Models: `/v1/models*`, verify/capabilities/health/provider
- Business: `/v1/products*`, `/v1/crm/*`, `/v1/marketing/*`, `/v1/finance/*`, `/v1/revenue`
- Ops: `/v1/scheduler*`, `/v1/approvals*`, `/v1/audit`, `/v1/outbox`, `/v1/integrations`, `/v1/emergency-stop`
- Webhook: `/v1/webhooks/razorpay`

## Defects / Risks

- `/v1/executive/command` previously returned raw model tool_calls/null content (fixed this session).
- No SSE chat stream endpoint.
- In-process scheduler/state; not durable across multi-process production.
- SQLite persistence (`aixphonic_memory.db`) not PostgreSQL.
- Some endpoints return demo/aggregate values; business side effects need verification gates.
- Authn/authz not enforced as production boundary (CORS `*`).
- Error contracts inconsistent across endpoints.

## Strengths

- Clear domain separation started (CEO, computer_use, scheduler, persistence, workforce).
- Durable store for key records exists.
- Emergency stop and approval concepts present.
- Tests cover core flows (80 pass).