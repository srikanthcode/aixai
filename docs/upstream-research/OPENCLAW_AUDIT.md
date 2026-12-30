# OpenClaw — Source Code Audit

- **Repository:** https://github.com/openclaw/openclaw
- **Commit SHA:** `2add5b62718d30ad7f79839d47e0833869d3f15e`
- **Commit date:** 2026-12-28T15:16:15-05:00
- **Version / License:** `2026.12.21` / MIT
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\openclaw`
- **Method:** direct source inspection, package manifest and test inventory.

## Repository shape
TypeScript monorepo; `src/` contains agent runtime, CLI, gateway, cron scheduler, ACP, channels, context engine, plugin host, audit modules. `extensions/` holds independent channel/provider/plugin packages. `package.json` declares SQLite and PostgreSQL storage with versioned state (43) and agent (50) schemas; ~57,500 TS files including tests.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Agent runtime / workspace | `src/agents/*`, `src/runtime.ts`, `src/runtime-artifacts.ts` |
| Scheduling | `src/cron/*` (`active-jobs.ts`, `active-hours.ts`, `command-runner.ts`, `completion-status.ts`) |
| ACP adapters | `src/acp`, `extensions/acpx/src/*` |
| Channels / messaging | `extensions/*`, `src/channels` |
| Provider breadth | `extensions/` provider packs (anthropic, bedrock, azure, etc.) |
| Context/memory | `src/context-engine`, `extensions/active-memory` |
| Durable state | SQLite/Postgres declared in manifest |

## Dependencies / platforms
Node/TypeScript toolchain; Windows, Linux, macOS. Optional SQLite or PostgreSQL. External providers require credentials. Large surface: not vendored into Aixphonic.

## Reuse verdict
`src/cron/*` patterns (active-hours gating, job state, manual runs) and multi-engine store design informed the existing Aixphonic scheduler and durable store. The scheduler is already a single authoritative implementation in `services/api/app/scheduler`; adding OpenClaw's runtime alongside it would create a competing scheduler, so only patterns were adopted. Channel messaging is out of scope unless explicitly authorized.

## Security notes
Existing Aixphonic controls retained: centralized model gateway, AutonomyEnforcer, emergency stop, audit logs, secret redaction. Messaging channel allowlists not enabled. No OpenClaw code or assets copied.
