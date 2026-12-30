# Bytebot — Source Code Audit

- **Repository:** https://github.com/bytebot-ai/bytebot
- **Commit SHA:** `3d37894ce07ef8d8b40adc7fd309ad96c2a71313`
- **Commit date:** 2025-09-11T11:36:50-04:00
- **License:** Apache License 2.0
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\bytebot`

## Repo shape
TypeScript/NestJS monorepo: `packages/bytebotd` (desktop daemon), `bytebot-agent`, `bytebot-agent-cc`, `bytebot-llm-proxy`, `bytebot-ui`, `shared`. No Python.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Computer-control API | `packages/bytebotd/src/computer-use/computer-use.controller.ts`, `computer-use.service.ts` (`action()`, `screenshot()`), DTO validation pipe |
| Input tracking / human takeover | `packages/bytebotd/src/input-tracking/*` (service, gateway, helpers) |
| MCP bridge | `packages/bytebotd/src/mcp/*` |
| Agent task loop | `packages/bytebot-agent/src/tasks`, `messages`, `summaries`, provider adapters |
| Shared types | `packages/shared/src/types` |

## Dependencies / platforms
Node.js + Docker-oriented Linux desktop image; requires container/VM infrastructure. Official Docker runtime absent locally (verified: `docker` missing in this workspace), so live environment provisioning cannot be verified here.

## Reuse verdict
Desktop action API shape (`move_mouse`, `click`, `type_keys`, `screenshot`) and human-takeover input-tracking pattern informed `backend/src/aixphonic/computer_use/desktop/desktop_driver.py`, `RuntimeWorkerManager` environment pool, and takeover manager. Container provisioning stays behind an adapter interface until a Docker/VM runtime is available.

## Security notes
Action validation, emergency-stop gating, and exclusive human-control leases enforced by Aixphonic runtime.
