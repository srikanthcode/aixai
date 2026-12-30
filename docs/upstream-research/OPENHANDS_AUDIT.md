# OpenHands — Source Code Audit

- **Repository:** https://github.com/OpenHands/OpenHands
- **Commit SHA:** `0451ea0a9d616bdd23297fc439e4b4eed999dc8a`
- **Commit date:** 2026-12-28T06:01:09-06:00
- **License:** MIT (Copyright 2025 OpenHands contributors)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\openhands`

## Repo shape
Current upstream layout is TypeScript/Electron + React Router app (`src/{api,components,services,stores,routes,...}`, `electron/`, `config/`, `docker/`, `helm/`) built around `@openhands/agent-canvas` and `@openhands/typescript-client` npm packages. 2,655 TS files, 18 Python files (tooling). Root `package.json` version 1.60.0.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Agent server adapter | `src/api/agent-server-adapter.ts` (69 KB), `agent-server-config.ts`, `agent-server-compatibility.ts` |
| ACP service | `src/api/acp-service/acp-service.api.ts` |
| Agent profiles | `src/api/agent-profiles-service/*` |
| Sandbox/dev container config | `docker/`, `.openhands/`, `helm/` |
| Engineering frontend | `src/routes`, `src/components`, `src/stores` |
| Test evidence | `__tests__`, `tests/`, `test-evidence/`, Playwright/Vitest configs |

## Dependencies / platforms
Node.js + npm; Docker for containerized agent runtime; provider keys. MIT license.

## Reuse verdict
Not vendored: the repo is now a desktop/web client over hosted-compatible agent servers, while Aixphonic already has an OpenCode worker + InstaBox VM adapter and sandboxed local workspace. Aixphonic's `engineering` adapter keeps OpenCode as primary and records OpenHands as an alternative. Verification uses actual pytest/build/diff evidence, not agent self-reporting.

## Security notes
Isolated workspaces only; no host credential exposure; deployment goes through approval queue.
