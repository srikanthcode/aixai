# License Matrix (verified from upstream LICENSE files)

| Project | Commit SHA | License | Reuse method in Aixphonic |
|---|---|---|---|
| AppuBot | `7ed107c0f944f9d3ca734876c7d04164e43c83d1` | Apache-2.0 (brand/assets/Rare UI excluded per NOTICE) | Independent reimplementation of ACP/MCP patterns; no files copied |
| OpenClaw | `2add5b62718d30ad7f79839d47e0833869d3f15e` | MIT | Patterns only (scheduler/store architecture) |
| Hermes Agent | `8b3b8e95cfc35085093a616f5f696a86ec2b8512` | MIT | Patterns only (skill lifecycle, layered memory) |
| Bytebot | `3d37894ce07ef8d8b40adc7fd309ad96c2a71313` | Apache-2.0 | Patterns only (desktop API, input tracking) |
| Agent S | `2398522ca3d4f321da241a9f67781d63587283b1` | Apache-2.0 | Adapter interface patterns only |
| Microsoft UFO | `eae3c0a8d168c47cb10df0652e293e092eda1078` | MIT | Independent Windows UIA adapter |
| Cua | `6071186cf2141a48ffdfee2b1b0aa23505564aaa` | MIT | Adapter contract only; cua-driver not vendored |
| Browser Use | `fb2d8d0d31b2ad1203c291c9f304a53e833d360f` | MIT | Existing Playwright driver retained; patterns only |
| OpenAdapt | `0ebff6e8a19b9c1110fb0e516fd85c8585d64ea7` | MIT | Patterns only (demonstration recorder) |
| OpenHands | `0451ea0a9d616bdd23297fc439e4b4eed999dc8a` | MIT | Alternative adapter only |

Notes: no proprietary cloud services, credentials, or hosted infrastructure were copied. Copyleft: none of the reused components are GPL/AGPL. No upstream source files are embedded; all Aixphonic modules are independently authored. Attribution recorded in `THIRD_PARTY_NOTICES.md`.
