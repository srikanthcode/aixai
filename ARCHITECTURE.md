# Aixphonic AI Company OS — Architecture

1. **Apps (`apps/`)**: Next.js Founder Control Center (`apps/dashboard`) + Flutter Mobile (`apps/mobile`).
2. **Services (`services/`)**: FastAPI Control Plane (`api`), Three-Brain AI CEO (`ai-ceo`), 12-Endpoint Gateway (`model-gateway`), LangGraph-style Orchestrator (`agent-orchestrator`), Real-Time Voice (`voice-engine`), Persistent Memory (`memory-engine`), 24/7 Strategic & Revenue Engines (`strategic-engine`, `revenue-engine`), Event-Driven Scheduler (`scheduler`), and Notifications (`notification-service`).
3. **22 AI Employees (`agents/`)**: Organized by department (`executive`, `research`, `engineering`, `sales`, `marketing`, `finance`, `support`, `security`), each with isolated prompts, routing, permissions, tools, and evaluators.
4. **Workers (`workers/`)**: InstaBox VM Wake-up + SSH OpenCode runner, Playwright Browser Worker, Deployment Worker, Background Worker.
5. **Engines (`engines/`)**: Product Discovery, Product Factory, Customer Acquisition, Business Growth, Workflow Engine, Decision Engine.
6. **Zero-Trust Security (`security/`)**: Prompt-injection quarantine, secret redaction, RBAC policies, signed approvals, global emergency stop.
7. **Unified Intelligence Foundation (`backend/src/aixphonic/`)**:
   - `intelligence/objective_engine.py`: hierarchical objective → initiative → project → workflow → assignment → task → action state in SQLite, bounded replans, dependency readiness.
   - `intelligence/capability_registry.py` + `configs/capabilities/capability_registry.yaml`: validated capability inventory mapped to upstream sources and Aixphonic adapters.
   - `tools/unified_registry.py`: single typed tool gate (schema, permissions, risk, timeout, retry, verification, audit) delegating to the same `AutonomyEnforcer` and emergency stop.
   - `runtime/execution_router.py`: 9-mode reliability-ordered selector (official API → MCP → native app API → semantic browser → sandbox → accessibility desktop → visual desktop → recorded workflow → human assisted).
   - `runtime/worker_manager.py`: resource-aware worker slots (one heavy slot default), leases, heartbeats, RAM/disk guards.
   - `security/credential_broker.py`: AES-GCM encrypted secrets, scope-checked retrieval, revocation, audit; never exposed to prompts/logs.
   - `memory/layers.py`: founder/company/employee/project/execution/customer memory with provenance, confidence, scope, retention, deletion, secret rejection.
   - `learning/skill_registry.py` + `learning/demonstrations.py`: candidate → test → founder approval → active/rollback/retire skill lifecycle; bounded redacted demo recorder/compiler.
   - `computer_use/desktop/windows_uia.py`: Windows UI Automation window enumeration (live-verified) and element inspection adapter.
   - `services/api/app/intelligence.py`: FastAPI router exposing these capabilities; mounted alongside existing routes with `/v1/intelligence/memory/*` namespace.
8. **Upstream Adapters (`upstream_adapters/`)**: 10 metadata-bound adapter packages plus shared contract; no upstream source vendored. Audits, license matrix, dependency matrix and integration strategy live in `docs/upstream-research/`.
