from upstream_adapters.registry import CapabilityAdapter

class Adapter(CapabilityAdapter):
    name = "microsoft_ufo"
    repo_url = "https://github.com/microsoft/UFO"
    commit_sha = "eae3c0a8d168c47cb10df0652e293e092eda1078"
    license = "MIT"
    capability_id = "windows_application_control"

