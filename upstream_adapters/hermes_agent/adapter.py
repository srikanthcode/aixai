from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "hermes_agent"
    repo_url = "https://github.com/NousResearch/hermes-agent"
    commit_sha = "8b3b8e95cfc35085093a616f5f696a86ec2b8512"
    license = "MIT"
    capability_id = "skill_learning"

