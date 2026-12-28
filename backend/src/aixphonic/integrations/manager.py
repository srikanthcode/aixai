"""Integration Center status & configuration inspector (never exposes raw secrets)."""
import os
from typing import Any, Dict, List


INTEGRATION_DEFINITIONS = [
    {"id": "astra_gateway", "name": "GPT-6.3 Astra Gateway", "category": "AI Model", "env_keys": ["ASTRA_API_KEY"], "scopes": ["chat.completions"]},
    {"id": "supertoken", "name": "SuperToken AI Gateway", "category": "AI Model", "env_keys": ["SUPERTOKEN_API_KEY"], "scopes": ["chat.completions"]},
    {"id": "fallback_gateway", "name": "FreeAI Fallback Gateway", "category": "AI Model", "env_keys": ["FALLBACK_API_KEY"], "scopes": ["chat.completions"]},
    {"id": "instabox", "name": "InstaBox 8GB Linux VM", "category": "Engineering", "env_keys": ["INSTABOX_SSH_USER"], "scopes": ["ssh.exec", "opencode"]},
    {"id": "github", "name": "GitHub App", "category": "Engineering", "env_keys": ["GITHUB_APP_ID"], "scopes": ["repo", "pull_requests"]},
    {"id": "vercel", "name": "Vercel Deployments", "category": "Deployment", "env_keys": ["VERCEL_TOKEN"], "scopes": ["deployments"]},
    {"id": "render", "name": "Render Cloud", "category": "Deployment", "env_keys": ["RENDER_API_KEY"], "scopes": ["services"]},
    {"id": "cloudflare", "name": "Cloudflare DNS", "category": "DNS", "env_keys": ["CLOUDFLARE_API_TOKEN"], "scopes": ["dns.write"]},
    {"id": "gmail", "name": "Gmail OAuth", "category": "Communication", "env_keys": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"], "scopes": ["gmail.readonly", "gmail.send"]},
    {"id": "razorpay", "name": "Razorpay Payments", "category": "Finance", "env_keys": ["RAZORPAY_KEY_ID", "RAZORPAY_WEBHOOK_SECRET"], "scopes": ["payments.read", "webhooks.verify"]},
    {"id": "livekit", "name": "LiveKit WebRTC Voice", "category": "Voice", "env_keys": ["LIVEKIT_URL", "LIVEKIT_API_KEY"], "scopes": ["rooms.create"]},
]


def list_integrations_status() -> List[Dict[str, Any]]:
    statuses: List[Dict[str, Any]] = []
    for item in INTEGRATION_DEFINITIONS:
        missing = [k for k in item["env_keys"] if not os.getenv(k)]
        statuses.append({
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "status": "configured" if not missing else "missing_credentials",
            "missing_env_keys": missing,
            "scopes": item["scopes"],
        })
    return statuses
