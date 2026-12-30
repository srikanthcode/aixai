# Dependency Matrix (verified from manifests/source)

| Project | Primary runtime | External services | Native / OS prerequisites | Hardware notes |
|---|---|---|---|---|
| AppuBot | TypeScript / Electron 44 / React 19 | Provider APIs, optional AppuBot Cloud, Connectors | macOS Swift helper; Windows/macOS/Linux via cua-driver; global input hooks | Native Rust build for driver |
| OpenClaw | Node.js / TypeScript | Messaging channels, LLM providers | SQLite or PostgreSQL; optional Docker | Large test suite (~57k TS files) |
| Hermes Agent | Python 3.11+ | LLM providers, optional Ollama | Filesystem skills/plugins | ~15k Python files |
| Bytebot | TypeScript / NestJS | LLM providers | Docker desktop container, X11 desktop | Container per desktop; RAM heavy |
| Agent S | Python 3.11+ | Vision + grounding model endpoints | Screenshot/input backend (pyautogui/OSWorld) | Vision model required |
| Microsoft UFO | Python 3.11+ | LLM provider | Windows UIA / Win32 / app COM automation | Windows desktop session |
| Cua | Rust 1.97+, Python, Node, Swift | Optional cloud kernels | QEMU / Docker / Apple Virtualization | 388 MB repo; heavy VMs |
| Browser Use | Python 3.11+ | LLM provider | Playwright Chromium | ~512 MB RAM typical |
| OpenAdapt | Python 3.11+ | None required for local replay | Desktop capture/input permissions | Large transducer modules |
| OpenHands | Node.js / TypeScript (v1.60.0) | Agent server backend, LLM provider | Docker for sandbox | Desktop (Electron) optional |

## Aixphonic runtime footprint
- Python FastAPI + SQLite (`aixphonic_memory.db`), httpx, cryptography, Playwright Chromium.
- Existing optional: pyautogui (gated `AIXPHONIC_ENABLE_DESKTOP=1`), InstaBox 8 GB VM via SSH.
- Verified locally: `python`, `git`, `node`, `npm`, `pnpm`, `uv` present; `docker` absent.
- Resource policy: one heavy execution environment at a time (`ResourceAwareWorkerManager`, `max_heavy=1`, ≥1024 MB free-RAM reserve).
