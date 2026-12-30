# AppuBot Source Code Audit

- **Upstream:** https://github.com/sarthakguptadev/AppuBot
- **Exact commit SHA:** `7ed107c0f944f9d3ca734876c7d04164e43c83d1`
- **Commit date:** 2026-12-28 23:36:26 +0530 (`The web app says things in place, with no popups (#822)`)
- **Clone:** shallow clone into isolated workspace `%\TEMP%\opencode\appubot-research`.
- **License:** Apache License 2.0 (`LICENSE`, `NOTICE`), with brand, asset, Rare UI and third-party exclusions.
- **Method:** direct source inspection. No implementation detail below comes from marketing copy.

> Aixphonic is not affiliated with, endorsed by, or sponsored by AppuBot. No AppuBot name, logo, app icon, robot face, `ai.appubot.desktop` app ID, or `appubot://` scheme is reused.

## 1. Repo inventory (verified)

| Path | Stack | Verified purpose |
|---|---|---|
| `apps/desktop` | TypeScript, Electron 44, React 19, electron-vite | Main desktop app; `src/main`, `src/preload`, `src/renderer`. |
| `packages/protocol` | TypeScript + Zod | Wire schemas (`src/wire.ts`, `src/entities.ts`), catalogs, pairing grants, skills/workflows/sandbox/cloud contracts. |
| `packages/client` | TypeScript + Zod | `GatewayClient` (WebSocket JSON RPC), `RelaySession`, `connect.ts`, `sandboxDesktop.ts`. |
| `packages/chat-core` | TypeScript | Chat turns, approval presentation (`src/approval.ts`), bot roster, transcripts, i18n. |
| `packages/agent-runtime` | TypeScript + Zod | ACP client runtime spawning ACP agents as child processes. |
| `packages/mcp-bridge` | TypeScript, `@modelcontextprotocol/sdk`, `ws` | Stdio MCP bridge spawned by ACP agents; standalone MCP mode (`outside.ts`). |
| `packages/connections` | TypeScript | Connector/account integrations. |
| `packages/whatsapp` | TypeScript | Vendored Baileys WhatsApp client. |
| `packages/theme` | TypeScript | UI themes. |
| `native/appubot-helper` | SwiftPM (macOS 13+) | AX tree, screenshots, input, window management, clipboard, watcher. |
| `native/cua-driver` | Shell + Git patches | Builds `@trycua/cua-driver` 0.35.4 from trycua/cua commit `d74a9cab3fb2e80ab7f0cef47025ec828586ea75` (Rust 1.97.1), applying three platform patches; cross-platform UIA/AX/AT-SPI + DXGI/ScreenCaptureKit/X11 capture. |
| `native/caramel` | C++ / CMake / Node-API | Native acceleration addon. |
| `.github/workflows` | YAML | `ci.yml`, `cua-driver.yml`, `computer-bench.yml`, `driver-bench.yml`, `caramel.yml`, `appstore.yml`, `ios.yml`, `android.yml`, `release.yml`. |

## 2. Agent Client Protocol (ACP)

Files: `packages/agent-runtime/src/index.ts` (`createAgentRuntime`), `process.ts` (`AgentSession`: `start`, `prompt`, `extMethod`, `steer`, `cancel`, `setMode`, `setModel`, `setEffort`, `setOption`, `probe`, `login`, `logout`, `close`, `toAcpMcpServers`), `providers.ts` (`BUILTIN_PROVIDERS`, `resolveAdapterBin`, `builtinInstallHint`, `withStartEffort`), `normalize.ts` (`TurnAssembler`, `extractConfig`, `mapToolKind`), `elicitation.ts`, `login.ts`, `spawn.ts`, `terminals.ts`, `types.ts`, `registry/*`.

Dependencies: `@agentclientprotocol/sdk` ^1.8.0, `@agentclientprotocol/claude-agent-acp` ^0.89.1, `@agentclientprotocol/codex-acp` ^2.2.2, `zod` ^4.1.0.

Built-in specs: `claude-code` / `codex` spawn bundled ACP adapters (`$node`) driving the user's installed CLI (`adapterCli`); `cursor` (`cursor-agent acp`), `grok` (`grok --permission-mode default agent --no-leader stdio`), `copilot` (`copilot --acp`), `opencode` (`opencode acp`) use native ACP modes. `apartSpec` / `launcherScript` wrap launches for macOS TCC isolation. Auth runs provider CLI login via PTY (`deviceLogin.ts`); no private session-token extraction.

**Reuse verdict:** `packages/agent-runtime` is tightly coupled to `@appubot/protocol` and Electron main-process services (`CoreCtx`), so copying it whole would drag in the AppuBot app. Aixphonic implements an independent ACP JSON-RPC stdio client (`backend/src/aixphonic/acp_runtime/`) following the same session lifecycle, streaming events, permission requests, cancellation and MCP-server mapping. The adapter provider map below is derived from verified upstream CLI invocations, not guessed.

## 3. MCP tool bridge

Files: `packages/mcp-bridge/src/bridge.ts` (per-session stdio `McpServer`, `GatewayClient` over WebSocket, `screen()` translating tool calls to `computer.act` / `computer.batch`), `computerCalls.ts` (`stepAction`, `computerCalls` mapping `computer_*` tools to `ComputerAction`), `tools.ts` (Zod tool schemas: computer, browser, desktop, apps, vault, user, bot, mac_files), `outsideServer.ts` (MCP mode for external clients), `connectorTools.ts`, `dashboardTools.ts`, `workflowTools.ts`, `libraryTools.ts`, `deviceTools.ts`, `floorHook.ts`.

Dependencies: `@modelcontextprotocol/sdk` ^1.32.0, `ws` ^8.22.0, `zod` ^4.1.0.

Key behavior: tools are registered via `server.registerTool(name, {description, inputSchema, _meta})`; all screen tools send one action or a batch and return text plus an optional base64 image frame. Tool visibility is gated by env flags (`APPUBOT_COMPUTER_USE`, `APPUBOT_BROWSER`, `APPUBOT_APPS`, `APPUBOT_CONNECTORS`, `APPUBOT_MAC_FILES`).

**Reuse verdict:** the Zod tool catalog and `stepAction` translation are clean Apache-2.0 material, but the bridge assumes AppuBot's local gateway token and WebSocket API. Aixphonic implements `backend/src/aixphonic/mcp_bridge/` with explicit input/output schemas, permission requirements, risk classification, resource scope, timeout, audit policy and verification requirements on every tool.

## 4. Native computer-use drivers

- **Cross-platform core:** `native/cua-driver/build.sh` fetches `trycua/cua` commit `d74a9cab3fb2e80ab7f0cef47025ec828586ea75` (`@trycua/cua-driver` 0.35.4, Rust 1.97.1), applies `patches/windows-list-windows-without-the-uia-desktop.patch`, `patches/macos-ax-batched-reads.patch`, `patches/linux-atspi-read-siblings-together.patch` and builds `libcua_driver_sdk.so` / `dylib` / `cua_driver_sdk.dll`. Linux build uses Debian 11 in Docker (`build-linux.sh`) for glibc 2.31 compatibility. Supported triples: linux-x64/arm64-gnu, darwin-x64/arm64, win32-x64/arm64-msvc.
- **Windows:** `apps/desktop/src/main/core/services/cuaWindows.ts` (`WindowsWindow`, `WindowsWindows`, `SETTLE_GAP_MS`, `staleToken`, `coveredInBackground`), `foreground.ts` (`PS_FOREGROUND_SCRIPT`, `parsePsLine`), `inputRecorder.ts` (`InputRecorder`, `uiohook-napi`). Windows UIA + DXGI capture via Cua driver; the patch avoids the UIA desktop hang by using `EnumWindows` + `FindWindowExW` and `DWMWA_CLOAKED`.
- **macOS:** `native/appubot-helper/Sources/appubot-helper/` (`Commands.swift`, `AX.swift`, `ElementTable.swift`, `Screen.swift`, `Input.swift`, `Keys.swift`, `Takeover.swift`, `SecureFields.swift`, `Watcher.swift`, `LiveVideo.swift`), plus `Sources/HeyAppuCore/`. Long-lived newline-delimited JSON protocol on stdin/stdout, sequential command queue, TCC Accessibility + Screen Recording required, macOS 13+ (14+ for ScreenCaptureKit fallback).
- **Linux:** `apps/desktop/src/main/core/services/cuaLinux.ts` (`LinuxRoutes`, `elementAt`, `scrollBarFor`, `frontPastPanels`), `cuaLinuxFocus.ts`, `agentCursor.ts` (X11 only, compositing desktop required). AT-SPI accessibility, X11 root coordinates. Wayland is not supported for pointer placement/screen capture.
- **Semantic targeting pipeline:** `apps/desktop/src/main/core/services/computerBackend.ts` (`ComputerBackend`, `WindowGeometry`, `WindowList`, `ElementRow`, `Shot`, `Perms`), `cuaBackend.ts` (`CuaBackend`, `findLabel`, `findField`, `shownText`, `pickWindow`, `NOTHING_LISTED`), `computerView.ts` (`readWhole`, `follow`, `readChanges`, `listShows`). Semantic element tokens/roles/labels come first; visual coordinates only when the accessibility tree lists nothing, with explicit `NOTHING_LISTED` messaging.

**Reuse verdict:** AppuBot's Cua patches are Apache-2.0 upstream adaptations, but `@trycua/cua-driver` is an external native binary dependency with its own licensing and OS prerequisites; it is not vendored into Aixphonic. Aixphonic defines a platform-independent driver interface with independent Windows UIA/PowerShell, Linux X11/Xvfb, and macOS extension interfaces.

## 5. Execution flow: instruction to completed computer action

1. Message enters `apps/desktop/src/main/core/services/chat.ts` / `agentBridge.ts` (`AgentBridgeService`), selecting provider, model, and approval mode (`ask`, `edits`, `auto`, `full` via `approvalLevel` / `permissionChoice`).
2. `createAgentRuntime` / `AgentSession.start` spawns the ACP agent with a per-session MCP bridge (`bridge.ts` via `toAcpMcpServers`, env `APPUBOT_TOKEN`, `APPUBOT_GATEWAY_URL`, `APPUBOT_THREAD_ID`, `APPUBOT_COMPUTER_USE`).
3. `AgentSession.prompt` streams ACP `session/update` into `TurnAssembler` (`normalize.ts`): text, tool calls, permission requests.
4. Consequential calls raise approval UI (`chat-core/src/approval.ts`: `approvalTitle`, `wantsTo`, `argumentRows`) backed by ACP permission options (`allow_once`, `allow_always`, `reject_once`, `reject_always`).
5. On approval, `bridge.ts` → `screen()` → `GatewayClient.call('computer.act' | 'computer.batch')` → main `gateway.ts` → `services/computer.ts` (`act`, `batch`, `screenshot`, `cuaCall`, `typeSecret`, `windowAtPoint`) → `CuaBackend` / `CuaWindows` / `CuaLinux` / macOS helper.
6. `CuaBackend` reads window geometry + AX elements, resolves semantic tokens (`findLabel`, `findField`), executes, then re-observes (`look`: `window`, `picture`, `changes`, `elements`, `auto`) returning text and base64 image frame.
7. `ScreenControlHolder` (`screenControl.ts`) and `services/actorLease.ts` enforce exclusive control ownership; `liveView.ts` / `liveFrames.ts` stream desktop frames to paired devices.

## 6. Other verified subsystems

- **Pairing & remote devices:** `services/devices.ts` (`DevicesService`: 6-digit codes, `startPairing`, `pairByGrant`, hashed device tokens, online flags, revoke/rename), `packages/protocol/src/pairGrant.ts` (`verifyPairGrant`), `auth.ts`, `tailscale.ts`, `connect.ts`, `packages/client/src/relaySession.ts` (`RelaySession`, end-to-end encrypted relay transport). AppuBot Cloud uses proprietary services not in this repo.
- **Teach a Task:** `services/teach.ts` (`TeachService`, `LiveRecorder`, `describeEvent`, `evenlySpaced`, `MAX_EVENTS=400`, `MAX_SHOTS=12`), `inputRecorder.ts` (`InputRecorder`, `uiohook-napi` global hooks), `electron/inputWatch.ts`; recording turned into `SKILL.md` through `save_skill` in the agent chat.
- **Skills / marketplace:** `services/skills.ts` (`SkillsService`, `parseSkillMd`, `renderSkillMd`, `skillSlug`, `.claude/skills/<name>/SKILL.md`, `.appubot-taught` / `.appubot-marketplace` markers, bounded download `SKILL_INSTALL_BYTES_MAX`), `packages/protocol/src/marketplace.ts` and `marketplaceSkills.json`.
- **Memory:** `services/memoryIndex.ts`, `memorySearch.ts`, `memoryEmbedder.ts`, `memoryEmbedCore.ts`, `packages/protocol/src/library.ts`.
- **Routines / schedules:** `services/routines.ts` (`RoutinesService`, `validateCron`, `lastDueOf`, `CATCH_UP_MS=10*60_000`, `ROUTINE_RUNS_KEPT=2000`), `services/heyAppu/routines.ts` (`RoutineRecorder`, `RoutineStore`). `croner` ^10.0.0.
- **Multi-agent collaboration:** `services/handoffs.ts` (`HandoffService`), `services/groups.ts`, `services/bots.ts`, `services/botBundle.ts`.
- **Model fallback:** `packages/protocol/src/modelPick.ts`, `modelCatalog.ts`, `model/manifest.ts`, `freeModels.ts`, `limits.ts`; `services/providers.ts`, `modelEndpoints.ts`.
- **Messengers:** `telegramRunner.ts`, `slackClient.ts`, `discordClient.ts`, `whatsappClient.ts`, `imessageClient.ts`, `messengers.ts`. Filtered by allowlisted user identities.

## 7. Platform limitations (verified in source)

- **Windows:** requires UIA/DXGI from `@trycua/cua-driver`; global input hooks via `uiohook-napi`; `computer.ts` explicitly guards screen capture failures. No Wayland equivalent needed.
- **Linux:** X11 + compositing desktop + AT-SPI (`cuaBackend.ts`, `agentCursor.ts`, `computer.ts` error note). Wayland pointer placement and capture unsupported. `hello` input watchers need an X11 session; `cuaLinux.test.ts` runs against Xvfb + window manager + accessibility bus.
- **macOS:** Swift helper requires macOS 13+, ScreenCaptureKit fallback macOS 14+, TCC Accessibility, Screen Recording, and Input Monitoring; `apartSpec` needed so agent-spawned CLIs don't inherit TCC from the Electron bundle.
- **Cloud:** AppuBot Cloud (`Starter/Pro/Ultra`, sandbox desktop, noVNC) is a hosted service; the open-source repo contains client-side consumers (`sandboxDesktop.ts`, `packages/protocol/src/sandbox.ts`, `heyAppuCloud.ts`) but **not** the cloud backend or provisioned VMs.
- **Mobile apps:** App Store / Google Play binaries are external; only pairing and relay clients live here.
- **Connectors:** Composio integration (`services/composio*.ts`) requires external API keys/accounts; not bundled data or services.

## 8. Security risks and mitigations observed

| Risk | Upstream handling | Aixphonic integration requirement |
|---|---|---|
| Prompt injection from web/AX/terminal text | `security.protection.prompt_injection` equivalent + untrusted-content flags | Keep `inspect_untrusted_text` quarantine on every observation; never let page text alter policy. |
| Over-broad agent permissions | 4 approval levels + per-tool ACP permission options | Map `ask`/`edits`/`auto`/`full_workspace` to deterministic tool policy; never let model self-escalate. |
| Secret capture during recording | `SecureFields.swift`, `PrivateRegion.swift`, `typeSecret`, vault gating | Redact secrets from skill recordings and redact secrets in all audit logs. |
| Conflicting human/AI control | `actorLease.ts`, `ScreenControlHolder`, `Takeover.swift`, `ChangeGate.swift` | Exclusive control lease with checkpoint + fresh observation on return. |
| Untrusted third-party skills | size/directory bounds + marketplace markers | Require explicit security review before install; no auto-trust. |
| Replay / rogue device | 6-digit short-lived pairing, hashed tokens, `GrantsSeen` | Short-lived HMAC pairing tokens, nonce replay cache, mutual auth, outbound worker connection, revocation. |
| Unbounded actions | `MAX_EVENTS`, `MAX_SHOTS`, budgets, timeouts | Step budgets, per-tool timeouts, CPU/memory caps, one heavy task on 8 GB InstaBox. |

## 9. Integration recommendations

1. **Do not vendor `apps/desktop` or `native/cua-driver` wholesale.** Coupling to `@appubot/protocol` and Electron is high; native driver requires Rust and system accessibility libraries.
2. **Reuse the design, implement independent Aixphonic modules:** ACP stdio client, MCP tool bridge with explicit risk/schema/audit metadata, semantic browser driver over the existing `IsolatedBrowserDriver`, Windows UIA worker, Linux Xvfb/X11 worker, Teach-a-Task recorder, skill library.
3. **Preserve the existing Aixphonic control plane** (`services/api/app/main.py`, `ComputerUseRuntime`, `ClosedLoopRunner`, 22 employees, 5 primary + 7 fallback models, durable SQLite store, existing scheduler). Register new capabilities as routers and modules, not a parallel orchestrator.
4. **Honest capability reporting:** report platform support only after a live driver check; keep `AIXPHONIC_ENABLE_DESKTOP=1` gating; one heavy task at a time on the 8 GB InstaBox worker.
5. **Licensing:** preserve Apache-2.0 notices, do not reuse AppuBot trademarks/assets/Rare UI, and review `@trycua/cua-driver` separately if ever adopted.
