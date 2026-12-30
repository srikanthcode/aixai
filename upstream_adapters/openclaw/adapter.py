from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "openclaw"
    repo_url = "https://github.com/openclaw/openclaw"
    commit_sha = "2add5b62718d30ad7f79839d47e0833869d3f15e"
    license = "MIT"
    capability_id = "autonomous_runtime"

