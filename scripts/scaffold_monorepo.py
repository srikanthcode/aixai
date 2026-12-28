"""Generate the complete Aixphonic monorepo folder structure and core modules."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.agent_registry import EMPLOYEE_SPECS  # noqa: E402


def write(rel_path: str, content: str) -> None:
    p = ROOT / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text(content, encoding="utf-8")


def scaffold_agents() -> None:
    write("agents/__init__.py", "")
    write("agents/base/__init__.py", "")
    for emp_id, folder_dept, slug, name, dept, model, chain, level, tools in EMPLOYEE_SPECS:
        base = f"agents/{folder_dept}/{slug}"
        write(f"agents/{folder_dept}/__init__.py", "")
        write(f"{base}/__init__.py", "from .agent import create_agent\n")
        write(
            f"{base}/agent.py",
            f'''from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="{emp_id}",
            slug="{slug}",
            name="{name}",
            department="{dept}",
            role_summary="{name} responsible for {dept} operations at Aixphonic.",
            primary_model="{model}",
            fallback_chain={chain!r},
            autonomy_level={level},
        ),
        tools={tools!r},
    )
''',
        )
        write(f"{base}/config.yaml", f"id: {emp_id}\nslug: {slug}\nname: {name}\ndepartment: {dept}\nautonomy_level: {level}\n")
        write(f"{base}/system_prompt.md", f"# {name}\nYou are {name} ({emp_id}) at Aixphonic. Deliver verified, revenue-aligned outcomes.\n")
        write(f"{base}/responsibilities.md", f"# Responsibilities\n- Department: {dept}\n- Tools: {tools}\n")
        write(f"{base}/permissions.yaml", f"autonomy_level: {level}\nallowed_tools: {tools}\n")
        write(f"{base}/model_routing.yaml", f"primary: {model}\nfallback_chain: {chain}\n")
        write(f"{base}/tools.py", f"ALLOWED_TOOLS = {tools!r}\n")
        write(f"{base}/workflows.py", 'DEFAULT_LIFECYCLE = ["Discover", "Plan", "Execute", "Verify", "Complete"]\n')
        write(f"{base}/evaluator.py", 'def evaluate_outcome(success: bool, evidence: str) -> dict:\n    return {"verified": bool(success and evidence), "evidence": evidence}\n')
        write(f"{base}/memory.py", f'MEMORY_NAMESPACE = "agent:{emp_id}:{slug}"\n')


def scaffold_services() -> None:
    # services/ai-ceo
    write("services/ai-ceo/__init__.py", "")
    write("services/ai-ceo/ceo.py", '"""Three-Brain AI CEO coordinator."""\nfrom services.api.app.ceo.brains import BrainCoordinator, CommunicationBrain, StrategicBrain, ExecutionBrain\n')
    for sub in [
        "brains/communication_brain.py", "brains/strategic_brain.py", "brains/execution_brain.py", "brains/brain_coordinator.py",
        "communication/conversation_manager.py", "communication/founder_chat.py", "communication/founder_voice.py",
        "communication/context_manager.py", "communication/intent_detector.py", "communication/language_detector.py",
        "communication/interruption_handler.py", "communication/response_generator.py", "communication/proactive_communication.py",
        "founder_intelligence/founder_profile.py", "founder_intelligence/preference_manager.py", "founder_intelligence/instruction_history.py",
        "founder_intelligence/feedback_processor.py", "founder_intelligence/goal_manager.py", "founder_intelligence/conversation_memory.py",
        "strategy/strategic_planner.py", "strategy/opportunity_evaluator.py", "strategy/business_analyzer.py",
        "strategy/revenue_planner.py", "strategy/growth_planner.py", "strategy/risk_analyzer.py", "strategy/decision_maker.py",
        "management/employee_manager.py", "management/department_manager.py", "management/task_delegator.py",
        "management/resource_allocator.py", "management/performance_evaluator.py", "management/escalation_manager.py",
        "continuous_intelligence/strategic_loop.py", "continuous_intelligence/company_observer.py", "continuous_intelligence/event_listener.py",
        "continuous_intelligence/opportunity_monitor.py", "continuous_intelligence/growth_monitor.py", "continuous_intelligence/revenue_monitor.py",
        "continuous_intelligence/state_manager.py", "reports/daily_report.py", "reports/weekly_report.py", "reports/financial_report.py",
        "reports/executive_summary.py",
    ]:
        write(f"services/ai-ceo/{sub}", f'"""Aixphonic AI CEO module: {sub}."""\n')

    # services/model-gateway
    for sub in [
        "main.py", "gateway.py", "config.py",
        "providers/base_provider.py", "providers/bansos_provider.py", "providers/supertoken_provider.py",
        "providers/fallback_provider.py", "providers/openai_compatible.py", "providers/ollama_provider.py",
        "models/registry.py", "models/capabilities.py",
        "routing/model_router.py", "routing/capability_router.py", "routing/task_router.py",
        "routing/context_router.py", "routing/fallback_manager.py", "routing/load_balancer.py",
        "reliability/circuit_breaker.py", "reliability/retry_manager.py", "reliability/timeout_manager.py",
        "reliability/rate_limiter.py", "reliability/concurrency_manager.py", "reliability/health_checker.py",
        "processing/streaming.py", "processing/tool_calling.py", "processing/reasoning_parser.py",
        "processing/json_validator.py", "processing/context_compression.py", "processing/token_counter.py",
        "evaluation/benchmark_runner.py", "monitoring/latency_tracker.py", "monitoring/usage_tracker.py",
        "monitoring/cost_tracker.py", "monitoring/availability_tracker.py",
    ]:
        write(f"services/model-gateway/{sub}", f'"""Aixphonic Model Gateway module: {sub}."""\n')

    # services/voice-engine
    for sub in [
        "main.py", "voice_server.py", "config.py",
        "realtime/livekit_server.py", "realtime/webrtc_manager.py", "realtime/audio_stream.py", "realtime/session_manager.py",
        "speech_to_text/faster_whisper.py", "speech_to_text/streaming_stt.py", "speech_to_text/language_detection.py",
        "text_to_speech/streaming_tts.py", "text_to_speech/tamil_voice.py", "text_to_speech/english_voice.py",
        "audio_processing/voice_activity_detection.py", "audio_processing/noise_suppression.py", "audio_processing/echo_cancellation.py",
        "conversation/turn_manager.py", "conversation/interruption_handler.py", "conversation/dialogue_manager.py",
        "commands/voice_command_parser.py", "commands/task_creator.py", "commands/approval_handler.py",
    ]:
        write(f"services/voice-engine/{sub}", f'"""Aixphonic Real-Time Voice Engine (WebRTC/LiveKit/Whisper/VAD/TTS): {sub}."""\n')

    # services/agent-orchestrator, memory-engine, strategic-engine, revenue-engine, scheduler, notification-service
    for svc, files in {
        "agent-orchestrator": [
            "orchestrator.py", "supervisor.py", "graphs/executive_graph.py", "graphs/engineering_graph.py",
            "execution/plan_executor.py", "execution/parallel_executor.py", "state/checkpoint_manager.py",
            "queues/task_queue.py", "queues/dead_letter_queue.py", "guardrails/loop_detector.py", "guardrails/emergency_stop.py",
        ],
        "memory-engine": [
            "memory_manager.py", "founder/preference_memory.py", "company/company_knowledge.py",
            "retrieval/vector_store.py", "retrieval/semantic_search.py", "lifecycle/memory_writer.py",
        ],
        "strategic-engine": [
            "strategy_engine.py", "monitoring/company_monitor.py", "intelligence/opportunity_detector.py",
            "planning/daily_planner.py", "optimization/improvement_loop.py",
        ],
        "revenue-engine": [
            "revenue_engine.py", "payments/razorpay_client.py", "payments/webhook_handler.py",
            "accounting/profit_calculator.py", "intelligence/revenue_forecaster.py", "reports/daily_revenue.py",
        ],
        "scheduler": ["scheduler.py", "event_dispatcher.py", "schedule.yaml"],
        "notification-service": ["notifier.py", "email_alerts.py", "dashboard_alerts.py"],
    }.items():
        for f in files:
            write(f"services/{svc}/{f}", f"# {svc}/{f}\n" if f.endswith(".yaml") else f'"""Aixphonic {svc} module: {f}."""\n')


def scaffold_workers_engines_integrations() -> None:
    workers = {
        "instabox-worker": ["main.py", "worker.py", "authentication.py", "heartbeat.py", "resource_monitor.py", "Dockerfile"],
        "opencode-worker": ["main.py", "opencode_adapter.py", "prompt_generator.py", "build_runner.py", "test_runner.py", "git_diff_analyzer.py", "result_verifier.py"],
        "browser-worker": ["main.py", "playwright_manager.py", "navigation.py", "screenshot.py", "security_policy.py"],
        "deployment-worker": ["main.py", "vercel_deployer.py", "render_deployer.py", "dns_manager.py", "rollback_manager.py"],
        "background-worker": ["main.py", "job_processor.py", "scheduled_jobs.py", "retry_handler.py"],
    }
    for w, files in workers.items():
        for f in files:
            write(f"workers/{w}/{f}", f"# {w}/{f}\n" if f == "Dockerfile" else f'"""Aixphonic worker module: {w}/{f}."""\n')

    engines = {
        "product-discovery": ["discovery_engine.py", "trend_research.py", "opportunity_scoring.py", "product_validation.py"],
        "product-factory": ["factory.py", "product_pipeline.py", "validation/business_case.py", "planning/prd_generator.py", "quality/quality_gate.py", "publishing/preview_deployer.py"],
        "customer-acquisition": ["acquisition_engine.py", "lead_discovery.py", "lead_qualification.py", "personalized_outreach.py", "consent_manager.py", "opt_out_manager.py"],
        "business-growth": ["growth_engine.py", "conversion_optimizer.py", "seo_optimizer.py", "growth_experiments.py"],
        "workflow-engine": ["workflow_builder.py", "workflow_registry.py", "workflow_runner.py"],
        "decision-engine": ["decision_manager.py", "evidence_evaluator.py", "approval_evaluator.py"],
    }
    for eng, files in engines.items():
        for f in files:
            write(f"engines/{eng}/{f}", f'"""Aixphonic engine module: {eng}/{f}."""\n')

    integrations = [
        "github", "vercel", "render", "gmail", "razorpay", "cloudflare",
        "netlify", "google-play", "search", "analytics", "social-media", "telephony", "storage",
    ]
    for integ in integrations:
        write(f"integrations/{integ}/client.py", f'"""Aixphonic integration client: {integ}."""\n')

    # tools, workflows, database, security, infrastructure, storage, scripts
    write("tools/registry.py", '''"""Centralized Tool Registry with schemas, risk levels, and permissions."""
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ToolDefinition:
    name: str
    risk_level: str
    requires_approval: bool
    timeout_seconds: int = 60


TOOL_REGISTRY: Dict[str, ToolDefinition] = {
    "web_search": ToolDefinition("web_search", "low", False, 30),
    "browser_navigate": ToolDefinition("browser_navigate", "medium", False, 60),
    "opencode_run": ToolDefinition("opencode_run", "high", False, 1800),
    "git_push": ToolDefinition("git_push", "high", False, 120),
    "deploy_production": ToolDefinition("deploy_production", "critical", True, 300),
    "send_external_email": ToolDefinition("send_external_email", "high", True, 30),
}
''')
    for wf in [
        "executive/daily_company_operations.yaml", "products/build_product.yaml",
        "customers/customer_project.yaml", "marketing/seo_campaign.yaml",
        "finance/verify_payment.yaml", "recovery/model_failure.yaml",
    ]:
        write(f"workflows/{wf}", f"name: {wf.split('/')[-1].replace('.yaml', '')}\nlifecycle: [Discover, Plan, Execute, Observe, Evaluate, Repair, Verify, Complete]\n")

    for db_file in [
        "connection.py", "session.py", "base.py", "alembic.ini",
        "models/founders.py", "models/employees.py", "models/tasks.py", "models/memories.py",
        "models/products.py", "models/customers.py", "models/payments.py", "models/audit_logs.py",
        "migrations/env.py", "seeds/seed_employees.py", "seeds/seed_models.py",
    ]:
        write(f"database/{db_file}", "# Alembic config\n" if db_file.endswith(".ini") else f'"""Database module: {db_file}."""\n')

    for sec_file in [
        "authentication/jwt.py", "authorization/rbac.py", "authorization/policy_engine.py",
        "secrets/secret_redaction.py", "protection/prompt_injection.py",
        "approvals/approval_manager.py", "audit/audit_logger.py", "emergency/kill_switch.py",
    ]:
        write(f"security/{sec_file}", f'"""Security module: {sec_file}."""\n')

    for infra_file in [
        "docker/api.Dockerfile", "docker/dashboard.Dockerfile", "docker/worker.Dockerfile",
        "compose/development.yml", "compose/production.yml",
        "render/render.yaml", "vercel/vercel.json",
        "instabox/setup.sh", "instabox/install-opencode.sh", "instabox/start-worker.sh",
        "monitoring/opentelemetry.yaml", "reverse-proxy/nginx.conf", "backup/backup.sh",
    ]:
        write(f"infrastructure/{infra_file}", f"# Infrastructure config: {infra_file}\n")

    write("storage/artifacts/.gitkeep", "")
    write("packages/shared-types/index.ts", "export interface AIEmployee { id: string; name: string; department: string; primary_model: string; status: string; }\n")


if __name__ == "__main__":
    scaffold_agents()
    scaffold_services()
    scaffold_workers_engines_integrations()
    print("Complete Aixphonic monorepo scaffolded successfully!")
