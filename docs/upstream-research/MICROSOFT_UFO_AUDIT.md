# Microsoft UFO — Source Code Audit

- **Repository:** https://github.com/microsoft/UFO
- **Commit SHA:** `eae3c0a8d168c47cb10df0652e293e092eda1078`
- **Commit date:** 2026-10-14T12:20:48+08:00
- **License:** MIT (Copyright Microsoft Corporation)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\microsoft_ufo`

## Repo shape
Python project (`ufo/`) plus Galaxy orchestrator (`galaxy/`). Key subsystems: `automator/`, `agents/`, `client/`, `experience/`, `prompter/`, `rag/`, `server/`, `tools/`.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Windows UI Automation / app control | `ufo/automator/ui_control/*`, `puppeteer.py`, `action_execution.py` |
| Application-native APIs | `ufo/automator/app_apis/{excel,word,powerpoint,shell,web}` (e.g. `excelclient.py` 17 KB, `shell_client.py` 46 KB) |
| Multi-device client | `ufo/client/client.py`, `ufo_client.py`, `computer.py`, `websocket.py`, `mcp` |
| Agent/state machine | `ufo/agents/{agent,memory,presenters,processors,states}` |
| Experience/RAG | `ufo/experience`, `ufo/rag` |

## Dependencies / platforms
Windows primary (UI Automation / Win32); Python 3.11+. Galaxy server components exist under `galaxy/`. Native UIA requires a Windows desktop session.

## Reuse verdict
Independent Windows UIA adapter (`backend/src/aixphonic/computer_use/desktop/windows_uia.py`) implements accessibility-tree inspection and semantic element actions via PowerShell/.NET UIAutomation, gated behind the same permission broker. App-specific API pattern (Excel/Word) represented in execution router as `native_application_api`. No UFO code copied.

## Security notes
Windows worker runs as the business user; no automatic elevation. UIA observations are treated as untrusted text and scanned for prompt injection.
