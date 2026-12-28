from importlib import import_module
from agents.agent_registry import EMPLOYEE_SPECS


def create_employee_by_slug(slug: str):
    for _, folder_dept, s, *_ in EMPLOYEE_SPECS:
        if s == slug:
            mod = import_module(f"agents.{folder_dept}.{s}.agent")
            return mod.create_agent()
    raise ValueError(f"Unknown employee slug: {slug}")
