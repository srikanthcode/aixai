from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "openadapt"
    repo_url = "https://github.com/OpenAdaptAI/OpenAdapt"
    commit_sha = "0ebff6e8a19b9c1110fb0e516fd85c8585d64ea7"
    license = "MIT"
    capability_id = "demonstration_learning"

