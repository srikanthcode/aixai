# Security Audit

## Present

- Emergency stop endpoint and state.
- Approval records/endpoints.
- Scoped filesystem root (`storage/workspace`).
- Allowlisted terminal executor.
- Prompt injection guard module exists.
- Secret redaction module exists.
- Audit logging table/store.

## Risks / Gaps

- CORS allows `*`.
- No production authn/session/RBAC enforced across routes.
- No credential broker with scoped injection proven end-to-end.
- Provider keys in env/config; must never reach logs/prompts/model context.
- Webhook security depends on configured secret; production must fail closed.
- Computer-use/browser/desktop actions need deterministic policy checks for every tool path.
- No evidence of download quarantine, network allowlist enforcement, or sandbox cleanup safety gates.

## Required

- Central policy engine for all tool calls.
- Auth + RBAC + device auth.
- Encrypted secrets vault/broker.
- Audit every consequential action with correlation IDs.
- E-stop cancels leases/workers; takeover revokes AI lease (prove).