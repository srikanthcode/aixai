# Agent Execution Audit

## Execution Paths

- CEO: `services/api/app/ceo/brains.py` (Communication/Strategic/Execution/Coordinator).
- Tasks: `services/api/app/main.py`, `backend/src/aixphonic/domains/company/autonomous_os.py`.
- Computer-use: `backend/src/aixphonic/computer_use/*` (runtime, planner, agent_runner, playwright_driver).
- Employee chat: `backend/src/aixphonic/domains/employees/employee_chat.py`.

## Verified

- `python -m pytest -q` -> `80 passed` (latest verified run; Windows asyncio teardown warning on stderr).
- Real CEO command returns real reply after fix.

## Defects / Gaps

- Not all task creation paths go through one authoritative objective/task state machine.
- Execution evidence is limited; many business actions can be marked completed without external side-effect verification.
- No durable queue/leases/heartbeats for long-running workers.
- Employee autonomy is bounded but not fully wired to real tool execution for all 22 roles.
- No proven multi-employee parallel project execution with artifacts.

## Required

- Single objective/task/run state machine.
- Tool/action evidence records.
- Verification gates before completion.
- Durable workflow runtime (Temporal or PG-backed) with idempotent side effects.