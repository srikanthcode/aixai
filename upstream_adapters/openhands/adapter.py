from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "openhands"
    repo_url = "https://github.com/OpenHands/OpenHands"
    commit_sha = "0451ea0a9d616bdd23297fc439e4b4eed999dc8a"
    license = "MIT"
    capability_id = "software_engineering"

