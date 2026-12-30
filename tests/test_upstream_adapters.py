"""Verify upstream adapter metadata/probes match audited clones."""
from __future__ import annotations

import importlib

EXPECTED = {
    "agent_s": ("2398522ca3d4f321da241a9f67781d63587283b1", "Apache-2.0"),
    "appubot": ("7ed107c0f944f9d3ca734876c7d04164e43c83d1", "Apache-2.0"),
    "browser_use": ("fb2d8d0d31b2ad1203c291c9f304a53e833d360f", "MIT"),
    "bytebot": ("3d37894ce07ef8d8b40adc7fd309ad96c2a71313", "Apache-2.0"),
    "cua": ("6071186cf2141a48ffdfee2b1b0aa23505564aaa", "MIT"),
    "hermes_agent": ("8b3b8e95cfc35085093a616f5f696a86ec2b8512", "MIT"),
    "microsoft_ufo": ("eae3c0a8d168c47cb10df0652e293e092eda1078", "MIT"),
    "openadapt": ("0ebff6e8a19b9c1110fb0e516fd85c8585d64ea7", "MIT"),
    "openclaw": ("2add5b62718d30ad7f79839d47e0833869d3f15e", "MIT"),
    "openhands": ("0451ea0a9d616bdd23297fc439e4b4eed999dc8a", "MIT"),
}


def test_all_upstream_adapters_probe_with_audited_metadata():
    for name, (sha, lic) in EXPECTED.items():
        mod = importlib.import_module(f"upstream_adapters.{name}.adapter")
        adapter = mod.Adapter()
        result = adapter.probe()
        assert result.ok is True
        assert result.data.get("commit_sha") == sha
        assert result.data.get("license") == lic
