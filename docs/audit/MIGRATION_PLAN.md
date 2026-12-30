# Migration Plan (Phased, Evidence-Gated)

## Phase 0 - Audit/Recovery (this slice)
- [x] Reproduce chat defect and capture evidence.
- [x] Fix chat null-content/tool_call response path.
- [x] Create `docs/audit/*`.
- [x] Create unified requirements matrix.
- [ ] Re-run full tests and record final output.

## Phase 1 - Critical Functionality
- Add SSE streaming for CEO/employee chat.
- Normalize model responses across all chat endpoints.
- Add frontend error/loading/cancel/retry states.
- Make Next.js authoritative; keep HTML legacy behind flag.

## Phase 2 - Durable Execution
- Introduce task/run/event state machine.
- Move scheduler/workflows to durable queue (Temporal or PG-backed).
- Add leases/checkpoints/idempotency/outbox replay.

## Phase 3 - Data/Production
- PostgreSQL + Alembic migration from SQLite.
- Auth/RBAC/secret vault.
- Observability.

## Phase 4 - Computer/Voice/Business
- Real desktop worker + live stream + takeover proof.
- Live voice (WebRTC/VAD/STT/TTS) Tamil/English.
- AGP sandbox lifecycle only after interface verification.
- Verified business workflows with approvals.

## Data Preservation
- Do not delete `aixphonic_memory.db` before migration verification.
- Backup before schema changes.