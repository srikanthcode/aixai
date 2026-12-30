# Integration Strategy

## Decision rule
1. **Reuse actual code** only when the upstream license permits, the module is small and stable, and it does not introduce a competing supervisor, scheduler, model gateway, or permission system.
2. **Adapter around a maintained SDK/API** when the upstream exposes a clean interface and can run as a worker behind Aixphonic's control plane.
3. **Independently implement a compatible component** when upstream code is tightly coupled to Electron/cloud/proprietary runtime, when its native binaries/toolchains are unavailable, or when embedding it would duplicate Aixphonic ownership.

## Findings that drove the choices
- **AppuBot:** Apache-2.0, but `agent-runtime` and `mcp-bridge` are coupled to Electron main-process services and WebSocket gateway; native `cua-driver` requires Rust/OS accessibility stacks. Aixphonic kept its independent ACP/MCP design and adopted schema/permission patterns.
- **OpenClaw:** MIT and very large (channels, gateway, cron). Aixphonic already has one authoritative scheduler (`services/api/app/scheduler`) and one durable store. Adopting OpenClaw runtime would create duplicate schedulers; patterns only.
- **Hermes Agent:** MIT. Its skill frontmatter/bundles/compaction and memory-provider layering were the strongest fit; Aixphonic implemented independent `SkillRegistry`, `ExperienceLearningEngine`, and six-layer `LayeredMemory`.
- **Bytebot / Cua:** both assume container/VM infrastructure (Docker absent locally). Aixphonic defines environment adapter contracts and a resource-aware worker pool; provisioning stays gated on available runtime.
- **Agent S / UFO:** Agent S needs a verified vision model; UFO targets Windows UIA. Aixphonic implemented a Windows UIA adapter and honest capability gating (no silent text model substitution for vision tasks).
- **Browser Use:** MIT. Its full agent loop would duplicate Aixphonic's `ClosedLoopRunner` and gateway; the existing Playwright driver already provides semantic observation, state verification, and injection scanning.
- **OpenAdapt:** MIT; large transducer runtime coupled to its own reactor. Patterns (bounded events, receipts, redaction, approval) adopted in independent demonstration recorder.
- **OpenHands:** MIT; current upstream is a TypeScript desktop/web client over agent-server packages. Existing OpenCode worker + scoped local sandbox retained as primary; OpenHands recorded as alternative adapter.

## Unified architecture guarantees
- One `ModelGateway` (existing) for all providers and fallbacks.
- One execution state system (`DurableStore` + `ObjectiveEngine` tables) — no second task database.
- One permission architecture: `AutonomyEnforcer` + `ComputerUsePermissionBroker` + `UnifiedToolRegistry` delegating to the same enforcer; `MCPToolServer` remains the MCP schema surface.
- One scheduler; one emergency-stop switch; one credential broker for secrets.
- Every imported capability is registered in `configs/capabilities/capability_registry.yaml` with honest status and test state.
