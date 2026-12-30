from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "bytebot"
    repo_url = "https://github.com/bytebot-ai/bytebot"
    commit_sha = "3d37894ce07ef8d8b40adc7fd309ad96c2a71313"
    license = "Apache-2.0"
    capability_id = "virtual_desktop_environments"

