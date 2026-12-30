# Open Source Compliance

Aixphonic AI Company OS is independently authored. Upstream projects were cloned into an isolated research workspace and inspected; no upstream source files, binaries, assets, logos, app identifiers, or hosted services are embedded or redistributed in this repository.

## Verified upstream licenses
| Project | License | Obligations | How Aixphonic complies |
|---|---|---|---|
| AppuBot | Apache-2.0 (brand/assets/Rare UI excluded) | attribution, NOTICE, no trademark use | independent code; attribution in THIRD_PARTY_NOTICES.md; no brand assets |
| OpenClaw | MIT | copyright + permission notice | pattern-only adoption; notice recorded |
| Hermes Agent | MIT | copyright + permission notice | pattern-only adoption; notice recorded |
| Bytebot | Apache-2.0 | attribution, NOTICE | pattern-only adoption; attribution recorded |
| Agent S | Apache-2.0 | attribution, NOTICE | adapter-interface patterns only; attribution recorded |
| Microsoft UFO | MIT | copyright + permission notice | independent UIA adapter; notice recorded |
| Cua | MIT | copyright + permission notice | contract only; cua-driver not vendored |
| Browser Use | MIT | copyright + permission notice | existing Playwright driver retained; notice recorded |
| OpenAdapt | MIT | copyright + permission notice | pattern-only adoption; notice recorded |
| OpenHands | MIT | copyright + permission notice | alternative adapter only; notice recorded |

## Copyleft / commercial checks
No GPL, LGPL, AGPL, SSPL, or source-available/copyleft-licensed upstream code was reused. No proprietary cloud APIs or credentials were copied. No hosted-service terms are bypassed. Third-party Python dependencies used directly (FastAPI, Pydantic, httpx, PyYAML, cryptography, Playwright, pytest) are MIT/BSD/Apache-2.0 compatible.

## Hosted services
None of the upstream cloud backends (AppuBot Cloud, Cua cloud, OpenHands hosted services, OpenClaw hosted relays) are used. All adapters run against local or founder-authorized infrastructure only.

## Software bill of materials
See `docs/SOFTWARE_BILL_OF_MATERIALS.json` for machine-readable component records.
