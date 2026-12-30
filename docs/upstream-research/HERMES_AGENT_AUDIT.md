# Hermes Agent — Source Code Audit

- **Repository:** https://github.com/NousResearch/hermes-agent
- **Commit SHA:** `8b3b8e95cfc35085093a616f5f696a86ec2b8512`
- **Commit date:** 2026-12-28T12:26:00-08:00
- **License:** MIT (Copyright 2025 Nous Research)
- **Clone:** `%TEMP%\opencode\aixphonic-upstream\hermes_agent`

## Repo shape
Large Python project (~15k `.py` incl. tests): `agent/`, `tools/`, `gateway/`, `hermes_cli/`, `skills/`, `plugins/`. Skills by domain (research, software-development, email, devops, media...).

## Verified capabilities
| Capability | Evidence |
|---|---|
| Skill parsing/install | `agent/skill_utils.py` (`parse_frontmatter`, `iter_installed_skill_mds`, platform matching), `skill_bundles.py`, `skill_commands.py` |
| Skill compaction | `agent/compaction/skills.py` |
| Persistent memory | `agent/memory_manager.py` (65 KB), `memory_provider.py`, `memory_context.py`, `memory_delta.py`, `memory_cron_retention.py` |
| Tool approval | `tools/approval.py`, `approval_context.py`, `approval_wrappers.py` |
| ACP bridge | `agent/acp_client.py`, `acp_openai_bridge.py` |
| Plugins | `plugins/browser`, `plugins/computer_use`, `plugins/model-providers` |

## Dependencies / platforms
Python 3.11+; Windows, Linux, macOS. Provider credentials external. Filesystem skills untrusted until reviewed.

## Reuse verdict
Skill lifecycle (frontmatter, bundles, platform filtering) and trace-to-skill learning informed independent `SkillRegistry` + `ExperienceLearningEngine` (`backend/src/aixphonic/learning/skill_registry.py`). Six memory layers in `backend/src/aixphonic/memory/layers.py` adopt multi-scope provenance memory. Upstream code not embedded; Aixphonic modules are independently authored.

## Security notes
Approval wrappers mapped to central `AutonomyEnforcer`; untrusted skills stay `pending` until test + founder approval.
