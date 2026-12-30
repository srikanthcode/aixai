# OpenAdapt — Source Code Audit

- **Repository:** https://github.com/OpenAdaptAI/OpenAdapt
- **Commit SHA:** `0ebff6e8a19b9c1110fb0e516fd85c8585d64ea7`
- **License:** MIT (Copyright 2023 MLDSAI Inc., Richard Abrich, contributors)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\openadapt` (sparse checkout; full clone failed initial Windows path checkout, re-cloned with longpaths + sparse)

## Repo shape
Python project `openadapt/` with large transducer runtime modules: `simplex_transducer.py` (214 KB), `transducer_fields.py` (199 KB), `transducer_obligations.py` (95 KB), `wrap_sdk.py`, `capability_runtime.py`, `capability_actuators.py`, `workstation_control.py`, `workstation_guard.py`, `receipt_verify.py`, `seal_claim.py`, `skills/`. Also `capabilities/`, `packages/`, `benchmarks/`.

## Verified capabilities
| Capability | Evidence |
|---|---|
| Recorded workflow runtime | `openadapt/transducer_v3_runtime.py`, `simplex_transducer.py` |
| Receipt / signing / evidence | `wrap_sdk.py` (`WrapOutcome`, `WrapReceipt`, signing-key loading, SHA-256 canonical receipts), `receipt_verify.py`, `seal_claim.py` |
| Capability runtime/actuators | `capability_runtime.py`, `capability_actuators.py` |
| Workstation control & guard | `workstation_control.py`, `workstation_guard.py`, `workstation_profile.py` |
| Skills | `openadapt/skills/openadapt-workflow-tools` |

## Dependencies / platforms
Python 3.11+; desktop recording/control; Windows/macOS/Linux adapters. Modern repo is much larger in scope than classic demo-replay.

## Reuse verdict
Patterns adopted into independent `DemonstrationRecorder` (`learning/demonstrations.py`) and `SkillRegistry`: bounded event capture, semantic action extraction, receipt-style provenance, parameterized replay. No code copied; the upstream modules are large and coupled to its reactor/runtime.

## Security notes
Recordings redact password/secret fields, drop private-window events, require founder review before activation, and cap event count/duration.
