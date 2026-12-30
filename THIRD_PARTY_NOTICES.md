# Third-party notices — Aixphonic AI Company OS

This build contains original Aixphonic code plus architectural patterns and specifications derived from the AppuBot open-source project (https://github.com/sarthakguptadev/AppuBot, commit `7ed107c0f944f9d3ca734876c7d04164e43c83d1`). No AppuBot source files, icons, logos, app identifiers, trademarks, or proprietary cloud services are copied or redistributed.

## Apache License 2.0 — AppuBot (reference only, upstream attribution preserved)

AppuBot
Copyright 2026 Sarthak Gupta (https://appu.bot)

Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0). Upstream `NOTICE` excludes the AppuBot name and brand, the Cloud promotional picture, Rare UI components under their own licence, and other third-party code. See upstream `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, and `TRADEMARKS.md` for exact terms.

### Upstream NOTICE content (reproduced for attribution)

1. The AppuBot name and brand (logo, app icon, robot face, `apps/desktop/resources`, `apps/desktop/src/renderer/src/assets/app-icon.png`) are not licensed under Apache-2.0. All rights reserved.
2. `apps/desktop/src/renderer/src/assets/cloud-promo.webp` is not licensed under Apache-2.0. All rights reserved.
3. `apps/desktop/src/renderer/src/components/rare` contains Rare UI by Swami Malode (https://rareui.com), used with permission under its own licence; not Apache-2.0, and not sublicensable separately.
4. Other third-party code keeps its own licence.

### Modified upstream files

None. Aixphonic's implementations are independently authored in `backend/src/aixphonic/`, `services/api/app/`, `workers/`, `apps/desktop-worker/`, and `native/`. No upstream file was modified or embedded.

## Reused / referenced open-source components (evaluate per dependency before installation)

| Component | Upstream license | Use in Aixphonic |
|---|---|---|
| `@agentclientprotocol/sdk` | MIT (Agent Client Protocol project) | Protocol reference for independent ACP JSON-RPC client implementation. |
| `@modelcontextprotocol/sdk` | MIT (Model Context Protocol project) | Protocol reference for tool schemas and MCP bridge design. |
| `@trycua/cua-driver` 0.35.4 (trycua/cua `d74a9cab`) | Verify package terms before any adoption | Evaluated only in audit; not vendored or linked. |
| `playwright` / Chromium | Apache-2.0 / BSD-style | Existing `IsolatedBrowserDriver` browser automation. |
| `FastAPI`, `Pydantic`, `Uvicorn`, `SQLAlchemy`, `httpx`, `PyYAML`, `pytest` | MIT / BSD | Existing Python control plane and tests. |
| `pyautogui` | BSD-3-Clause | Optional gated desktop driver (`AIXPHONIC_ENABLE_DESKTOP=1`). |
| `Electron` | MIT | Planned Windows desktop worker shell. |

## Upstream third-party attributions recorded in the audit

AppuBot's `THIRD_PARTY_NOTICES.md` credits Synara (MIT), T3 Code (MIT), Akeru Bot (MIT), MonoCode (MIT), shadcn/ui (MIT), Silero VAD (MIT), Rare UI (custom), Baileys (MIT), Caramel-2, MLX, Freefall, and browser/store badge assets. None of those assets or code are redistributed by Aixphonic.

## Audited upstream projects (research only — no code vendored)

| Project | Commit SHA | License | Copyright |
|---|---|---|---|
| AppuBot | `7ed107c0f944f9d3ca734876c7d04164e43c83d1` | Apache-2.0 | 2026 Sarthak Gupta |
| OpenClaw | `2add5b62718d30ad7f79839d47e0833869d3f15e` | MIT | 2026 OpenClaw Foundation |
| Hermes Agent | `8b3b8e95cfc35085093a616f5f696a86ec2b8512` | MIT | 2025 Nous Research |
| Bytebot | `3d37894ce07ef8d8b40adc7fd309ad96c2a71313` | Apache-2.0 | Bytebot contributors |
| Agent S | `2398522ca3d4f321da241a9f67781d63587283b1` | Apache-2.0 | Simular AI |
| Microsoft UFO | `eae3c0a8d168c47cb10df0652e293e092eda1078` | MIT | Microsoft Corporation |
| Cua | `6071186cf2141a48ffdfee2b1b0aa23505564aaa` | MIT | 2025 Cua AI, Inc. |
| Browser Use | `fb2d8d0d31b2ad1203c291c9f304a53e833d360f` | MIT | 2024 Gregor Zunic |
| OpenAdapt | `0ebff6e8a19b9c1110fb0e516fd85c8585d64ea7` | MIT | 2023 MLDSAI Inc., Richard Abrich, contributors |
| OpenHands | `0451ea0a9d616bdd23297fc439e4b4eed999dc8a` | MIT | 2025 OpenHands contributors |

Each notice and permission/license text is preserved in the respective upstream repository. Aixphonic modules informed by these projects are independently authored; see `docs/OPEN_SOURCE_COMPLIANCE.md` and `docs/SOFTWARE_BILL_OF_MATERIALS.json`.

## Trademark notice

Aixphonic is an independent project. It is not affiliated with, endorsed by, or sponsored by AppuBot, Sarthak Gupta, Anthropic, OpenAI, Google, xAI, GitHub, or any other named provider. All trademarks belong to their respective owners.
