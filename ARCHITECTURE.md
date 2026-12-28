# Aixphonic AI Company OS — Architecture

1. **Apps (`apps/`)**: Next.js Founder Control Center (`apps/dashboard`) + Flutter Mobile (`apps/mobile`).
2. **Services (`services/`)**: FastAPI Control Plane (`api`), Three-Brain AI CEO (`ai-ceo`), 12-Endpoint Gateway (`model-gateway`), LangGraph-style Orchestrator (`agent-orchestrator`), Real-Time Voice (`voice-engine`), Persistent Memory (`memory-engine`), 24/7 Strategic & Revenue Engines (`strategic-engine`, `revenue-engine`), Event-Driven Scheduler (`scheduler`), and Notifications (`notification-service`).
3. **22 AI Employees (`agents/`)**: Organized by department (`executive`, `research`, `engineering`, `sales`, `marketing`, `finance`, `support`, `security`), each with isolated prompts, routing, permissions, tools, and evaluators.
4. **Workers (`workers/`)**: InstaBox VM Wake-up + SSH OpenCode runner, Playwright Browser Worker, Deployment Worker, Background Worker.
5. **Engines (`engines/`)**: Product Discovery, Product Factory, Customer Acquisition, Business Growth, Workflow Engine, Decision Engine.
6. **Zero-Trust Security (`security/`)**: Prompt-injection quarantine, secret redaction, RBAC policies, signed approvals, global emergency stop.
