# Cua — Source Code Audit

- **Repository:** https://github.com/trycua/cua
- **Commit SHA:** `6071186cf2141a48ffdfee2b1b0aa23505564aaa`
- **Commit date:** 2026-12-28T20:14:34Z
- **License:** MIT (Copyright 2025 Cua AI, Inc.)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\cua`

## Repo shape
Large monorepo (≈388 MB checkout) with `libs/`: `cua`, `cua-driver`, `cua-bench`, `cua-bench-rl`, `cua-s1`, `cua-spacesd`, `lume`, `lumier`, `qemu-docker`, `python`, `typescript`. `cua-driver` ships Rust core + platform helpers (tests for Windows/macOS/Linux), producing native UIA/AX/AT-SPI + screen-capture SDKs.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Native computer-use driver | `libs/cua-driver/rust/src`, platform helpers, contract/fixtures |
| VM / sandbox provisioning | `libs/qemu-docker`, `libs/lume`, `libs/lumier` |
| Computer-use agent SDK | `libs/cua` (Python), `libs/typescript` |
| Benchmarks / RL environments | `libs/cua-bench`, `libs/cua-bench-rl`, `libs/cua-s1` |
| Spaces desktop | `libs/cua-spacesd`, Swift packages |

## Dependencies / platforms
Rust 1.97+, Node, Python, QEMU/Docker/macOS virtualization for VM backends. Heavy hardware requirement; 8 GB host cannot run Cua VM stacks concurrently with other heavy workers.

## Reuse verdict
Not vendored. Aixphonic defines an independent environment adapter contract and resource-aware worker pool (`runtime/worker_manager.py`) with one heavy slot. `cua-driver` binary/package terms require separate evaluation before adoption; apt/Node/Rust toolchains are not installed here, so nothing from Cua is claimed as live-verified.

## Security notes
VM provisioning requires explicit authorization and isolated network. Screenshot/input APIs would pass through Aixphonic permission broker if enabled.
