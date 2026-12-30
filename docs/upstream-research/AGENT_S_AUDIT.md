# Agent S — Source Code Audit

- **Repository:** https://github.com/simular-ai/Agent-S
- **Commit SHA:** `2398522ca3d4f321da241a9f67781d63587283b1`
- **Commit date:** 2026-12-26T10:23:44-10:00
- **License:** Apache License 2.0
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\agent_s`

## Repo shape
Python package `gui_agents/` containing `s1/`, `s2/`, `s2_5/`, `s3/`, plus newer `agent_s4/` project harness. Verified files:
- `gui_agents/s3/agents/agent_s.py`, `worker.py` (16 KB), `grounding.py` (29 KB), `code_agent.py`
- `gui_agents/s3/bbon/behavior_narrator.py`, `comparative_judge.py`
- `gui_agents/s2/agents/agent_s.py`, `manager.py`, `worker.py`, `grounding.py`
- `agent_s4/` with `driver.py`, `orchestrator.py`, `scoring.py`, `builder_sandbox.py`, `eval/`

## Verified capabilities
| Capability | Evidence |
|---|---|
| Hierarchical manager/worker planning | `s2/agents/manager.py`, `worker.py` |
| Visual grounding | `s3/agents/grounding.py` (`ACI`, `OSWorldACI` classes), `s3/agents/worker.py` |
| Screenshot-centric action loop | `s3/agents/agent_s.py`, `grounding.py` agent_action decorator |
| Evaluation harness | `agent_s4/scoring.py`, `eval/`, `benchmark_spec.py` |

## Dependencies / platforms
Python 3.11+; vision + grounding models required for visual mode; screenshot/input backend required (pyautogui/OSWorld or equivalent). No verified vision provider configured in this workspace, so screenshot grounding is honestly marked `pending_verified_vision_model`.

## Reuse verdict
Independent visual/grounding adapter interface built over existing `DesktopDriver` and `agent_planner`; hierarchical planning pattern maps to `ObjectiveEngine` levels. No Agent S code embedded.

## Security notes
Visual actions pass through central permission broker and autonomy levels; screenshots never bypass approval requirements.
