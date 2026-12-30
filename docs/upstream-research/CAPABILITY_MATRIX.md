# Capability Matrix — best implementation per overlapping capability

| Capability | Best verified source | Adopted implementation in Aixphonic | Status |
|---|---|---|---|
| Semantic browser control | Browser Use (`agent/service.py`, `browser/browser.py`, `ax.py`) | `computer_use/browser/playwright_driver.py` (real Playwright, isolated contexts, re-observe) | implemented / tested |
| Visual desktop grounding | Agent S (`s3/agents/grounding.py`, `worker.py`) | adapter interface + `desktop_driver.py` | adapter ready; vision model unverified |
| Windows UIA app control | Microsoft UFO (`ufo/automator`, `app_apis`) | `computer_use/desktop/windows_uia.py` | adapter implemented |
| Virtual desktop envs | Bytebot (`bytebotd/computer-use`, `input-tracking`) | `runtime/worker_manager.py` + environment contract | adapter ready; Docker absent |
| VM / sandbox provisioning | Cua (`libs/cua-driver`, `qemu-docker`, `lume`) | environment contract + resource pool | not adopted (no runtime) |
| Skill learning | Hermes Agent (`skill_utils.py`, `skill_bundles.py`, `compaction/skills.py`) | `learning/skill_registry.py` | implemented / tested |
| Demonstration replay | OpenAdapt (`wrap_sdk.py`, `transducer_v3_runtime.py`, `workstation_guard.py`) | `learning/demonstrations.py` | implemented / tested |
| Persistent memory | Hermes Agent (`memory_manager.py`, `memory_provider.py`) | `memory/layers.py` | implemented / tested |
| Autonomous runtime / cron | OpenClaw (`src/agents`, `src/cron`, `runtime.ts`) | existing `scheduler/` + `objective_engine.py` | implemented / tested |
| ACP runtime | AppuBot (`packages/agent-runtime`) + Hermes `acp_client.py` | `acp_runtime/` (existing pattern) | implemented |
| MCP tool bridge | AppuBot (`packages/mcp-bridge/src/tools.ts`) | `tools/unified_registry.py` + existing `tools/mcp/server.py` | implemented / tested |
| Software engineering | OpenHands (`src/api/agent-server-adapter.ts`) + OpenCode | existing OpenCode worker + InstaBox + local scoped terminal | implemented; InstaBox env-gated |

No capability is claimed live-verified without a passing run; pending items are listed honestly in `STATUS.md`.
