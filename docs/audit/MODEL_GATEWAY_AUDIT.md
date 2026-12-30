# Model Gateway Audit

## Implementation

- `services/api/app/gateway.py` - OpenAI-compatible chat completions, provider selection, fallback chain, circuit breaker, transient retries, metrics.
- Providers configured via env (`ASTRA_*`, `SUPERTOKEN_*`, `FALLBACK_*`), defaults include `https://std.ai.id/v1`.

## Evidence

- Real provider response observed via `/v1/executive/command`: model `st/deepseek-v4.1-flash-free` returned tool_calls/null content (reproduced defect source).
- Same endpoint after fix returned usable plain-text reply from deterministic/CEO path.

## Gaps

- No verified capability matrix persisted per model (tool calling/streaming/vision/audio).
- No streaming normalization endpoint for UI.
- No explicit handling for "tool_calls but no content" in all chat surfaces (fixed in CEO respond; other surfaces must be audited).
- Credential safety depends on env hygiene; no full secret-broker runtime proof.
- Vision/audio model claims unverified. 

## Required Fixes

- Central response normalization (text, tool_calls, structured output, refusal, empty content).
- SSE streaming pass-through.
- Provider health/capability probes with stored evidence.
- Never use text-only model for screenshot-grounded tasks.