from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "browser_use"
    repo_url = "https://github.com/browser-use/browser-use"
    commit_sha = "fb2d8d0d31b2ad1203c291c9f304a53e833d360f"
    license = "MIT"
    capability_id = "browser_semantic_control"

