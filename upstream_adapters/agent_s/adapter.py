from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "agent_s"
    repo_url = "https://github.com/simular-ai/Agent-S"
    commit_sha = "2398522ca3d4f321da241a9f67781d63587283b1"
    license = "Apache-2.0"
    capability_id = "visual_desktop_control"

