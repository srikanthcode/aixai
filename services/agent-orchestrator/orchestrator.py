"""Durable Agentic Workflow Orchestrator with loop guards & emergency stop."""
from typing import Callable, Dict, List

WORKFLOW_LIFECYCLE = [
    "Discover",
    "Plan",
    "Execute",
    "Observe",
    "Evaluate",
    "Repair",
    "Verify",
    "Complete",
]


class AgentOrchestrator:
    def __init__(self, emergency_stop_check: Callable[[], bool], max_steps: int = 20):
        self.emergency_stop_check = emergency_stop_check
        self.max_steps = max_steps

    def run_lifecycle(self, task_id: str, stages: List[str] | None = None) -> Dict[str, object]:
        executed: List[str] = []
        for idx, stage in enumerate(stages or WORKFLOW_LIFECYCLE):
            if self.emergency_stop_check():
                return {"task_id": task_id, "status": "halted_emergency_stop", "executed": executed}
            if idx >= self.max_steps:
                return {"task_id": task_id, "status": "halted_max_steps", "executed": executed}
            executed.append(stage)
        return {"task_id": task_id, "status": "completed", "executed": executed}
