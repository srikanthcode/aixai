# Aixphonic Computer-Use Workforce Guide

## Human-like AI employees
- Every employee (`emp-01` … `emp-22`) has a profile: role, personality, speech style, greeting, model chain.
- `GET /v1/employees/{id}/profile` – profile of an employee.
- `POST /v1/employees/{id}/chat` – talk naturally (Tamil / English / mixed). Social and status questions answer instantly from real records. Work instructions ("build…", "research…", "deploy…") create a real persisted task assigned to that employee and run it.

## Closed-loop computer control
- `POST /v1/computer-use/sessions` – create an isolated session for an employee with an objective.
- `POST /v1/computer-use/sessions/{id}/run` – the agent observes, plans (model JSON), executes authorized browser / terminal / filesystem / desktop actions, verifies, checkpoints, and recovers.
- Browser actions run against a real persistent Playwright Chromium context (navigate / type / click / select / scroll / wait / screenshot) with fresh DOM observation after each state change.
- Offline or when all model endpoints are down, the deterministic planner keeps basic flows working; deferred tasks are never marked completed.

## Workspace tools
- `GET /v1/workspace/files`, `GET /v1/workspace/file?path=...`, `POST /v1/workspace/file`, `POST /v1/workspace/terminal` – isolated under `storage/workspace`, path traversal blocked, binaries allowlisted.

## Safety
- Emergency stop blocks new execution at the API, runner, and tool layers.
- Founder can take manual control of any session; returning control forces fresh observation before AI resumes.
- Consequential actions require approval; external page text is treated as untrusted and prompt-injection scanned.
- Optional desktop driver only activates with `AIXPHONIC_ENABLE_DESKTOP=1` inside an isolated environment.
