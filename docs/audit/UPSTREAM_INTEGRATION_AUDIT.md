# Upstream Integration Audit

## Local Adapter/Metadata Evidence

- `upstream_adapters/` contains adapters for: agent_s, appubot, browser_use, bytebot, cua, hermes_agent, microsoft_ufo, openadapt, openclaw, openhands.
- `tests/test_upstream_adapters.py` passes (metadata/probe).
- Audit docs exist in `docs/upstream-research/` with SHAs/licenses.

## Reality Check

- Adapters/metadata presence is not the same as live integration.
- No evidence in this run of live OpenHands task execution, AGP/Cua/Bytebot environment provisioning, or OpenClaw messaging runtime.
- Reuse must follow license/attribution and verified interfaces.

## Required

- Capability matrix mapping adapter -> real callable path -> test evidence.
- Disable/label unavailable adapters in UI/API.
- Prefer supported SDK/API integrations over speculative browser automation.