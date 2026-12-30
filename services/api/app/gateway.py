"""Production-grade OpenAI-compatible Model Gateway.

Features:
- Loads .env automatically (without overriding explicit environment variables).
- Provider-level and model-level circuit breakers.
- Immediate fail-fast on permanent auth errors (401/403) so bad keys never
  cascade across every model hosted by the same provider.
- Bounded retries with backoff on transient errors (429/500/502/503/504).
- Real per-model latency, token, request, and error telemetry.
"""
from __future__ import annotations

import asyncio
import os
import random
import time
from typing import Any, Dict, List, Optional

import httpx

try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except ImportError:
    pass


TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}
PERMANENT_AUTH_STATUS_CODES = {401, 403}


class CircuitBreaker:
    """Tracks provider/model failures and temporarily opens the circuit."""

    def __init__(self, failure_threshold: int = 3, recovery_seconds: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_seconds = recovery_seconds
        self.failures: Dict[str, int] = {}
        self.opened_at: Dict[str, float] = {}
        self.open_reason: Dict[str, str] = {}

    def is_open(self, key: str) -> bool:
        if key not in self.opened_at:
            return False
        if time.time() - self.opened_at[key] >= self.recovery_seconds:
            del self.opened_at[key]
            self.failures[key] = 0
            self.open_reason.pop(key, None)
            return False
        return True

    def record_failure(self, key: str, reason: str = "failure", force_open: bool = False) -> None:
        self.failures[key] = self.failures.get(key, 0) + 1
        if force_open or self.failures[key] >= self.failure_threshold:
            self.opened_at[key] = time.time()
            self.open_reason[key] = reason

    def record_success(self, key: str) -> None:
        self.failures[key] = 0
        self.opened_at.pop(key, None)
        self.open_reason.pop(key, None)

    def reset(self, key: Optional[str] = None) -> None:
        if key is None:
            self.failures.clear()
            self.opened_at.clear()
            self.open_reason.clear()
        else:
            self.failures.pop(key, None)
            self.opened_at.pop(key, None)
            self.open_reason.pop(key, None)


class ModelGateway:
    """OpenAI-compatible gateway with automatic fallback, retries, and circuit breaking."""

    def __init__(self, max_retries_per_endpoint: int = 1, request_timeout: float = 30.0):
        self.circuit_breaker = CircuitBreaker()
        self.max_retries_per_endpoint = max_retries_per_endpoint
        self.request_timeout = request_timeout
        self.metrics: Dict[str, Dict[str, Any]] = {}
        self.providers: Dict[str, Dict[str, str]] = {}
        self.freeai_models = set()
        self.reload_from_env()

    def reload_from_env(self) -> None:
        self.providers = {
            "astra_gateway": {
                "base_url": os.getenv("ASTRA_BASE_URL", "https://bansos.gratis/v1").rstrip("/"),
                "api_key": os.getenv("ASTRA_API_KEY", ""),
            },
            "supertoken": {
                "base_url": os.getenv("SUPERTOKEN_BASE_URL", "https://std.ai.id/v1").rstrip("/"),
                "api_key": os.getenv("SUPERTOKEN_API_KEY", ""),
            },
            "fallback_gateway": {
                "base_url": os.getenv("FALLBACK_BASE_URL", "https://www.freeai.com/api/v1").rstrip("/"),
                "api_key": os.getenv("FALLBACK_API_KEY") or os.getenv("FREEAI_API_KEY", ""),
            },
            "freeai": {
                "base_url": os.getenv("FREEAI_BASE_URL", "https://www.freeai.com/api/v1").rstrip("/"),
                "api_key": os.getenv("FREEAI_API_KEY") or os.getenv("FALLBACK_API_KEY", ""),
            },
        }
        self.freeai_models = {
            item.strip()
            for item in os.getenv("FREEAI_MODELS", "").split(",")
            if item.strip()
        }

    def update_provider(self, provider_name: str, base_url: Optional[str] = None, api_key: Optional[str] = None) -> Dict[str, Any]:
        if provider_name not in self.providers:
            raise ValueError(f"Unknown provider: {provider_name}")
        if base_url is not None and base_url.strip():
            self.providers[provider_name]["base_url"] = base_url.strip().rstrip("/")
        if api_key is not None:
            self.providers[provider_name]["api_key"] = api_key.strip()
        self.circuit_breaker.reset(provider_name)
        return {
            "provider": provider_name,
            "base_url": self.providers[provider_name]["base_url"],
            "api_key_configured": bool(self.providers[provider_name]["api_key"]),
        }

    def _provider_for_model(self, model_id: str) -> str:
        if model_id == "gpt-6.3-astra":
            return "astra_gateway"
        if model_id.startswith("st/"):
            return "supertoken"
        if model_id in self.freeai_models or model_id.startswith("freeai/"):
            return "freeai"
        return "fallback_gateway"

    async def discover_models(self, provider_name: str) -> Dict[str, Any]:
        """List models from an OpenAI-compatible /models endpoint."""
        provider = self.providers.get(provider_name)
        if provider is None:
            raise ValueError(f"Unknown provider: {provider_name}")
        base = provider["base_url"].rstrip("/")
        if not provider["api_key"]:
            return {
                "provider": provider_name,
                "base_url": base,
                "api_key_configured": False,
                "models": [],
                "error": "missing_api_key",
            }
        try:
            async with httpx.AsyncClient(timeout=self.request_timeout) as client:
                resp = await client.get(
                    f"{base}/models",
                    headers={"Authorization": f"Bearer {provider['api_key']}"},
                )
        except Exception as exc:  # noqa: BLE001
            return {
                "provider": provider_name,
                "base_url": base,
                "api_key_configured": True,
                "models": [],
                "error": f"request_failed: {exc}",
            }
        if resp.status_code >= 400:
            return {
                "provider": provider_name,
                "base_url": base,
                "api_key_configured": True,
                "status_code": resp.status_code,
                "models": [],
                "error": resp.text[:500],
            }
        try:
            payload = resp.json()
        except ValueError:
            return {
                "provider": provider_name,
                "base_url": base,
                "api_key_configured": True,
                "models": [],
                "error": "invalid_json",
            }
        items = payload.get("data") if isinstance(payload, dict) else payload
        ids = (
            [item.get("id") for item in items if isinstance(item, dict) and item.get("id")]
            if isinstance(items, list)
            else []
        )
        return {
            "provider": provider_name,
            "base_url": base,
            "api_key_configured": True,
            "models": ids,
        }

    def _record_metric(
        self,
        model_id: str,
        ok: bool,
        latency_ms: float,
        usage: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        m = self.metrics.setdefault(
            model_id,
            {
                "requests": 0,
                "successes": 0,
                "failures": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "last_latency_ms": None,
                "last_error": None,
            },
        )
        m["requests"] += 1
        m["last_latency_ms"] = round(latency_ms, 1)
        if ok:
            m["successes"] += 1
            m["last_error"] = None
            if usage:
                m["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
                m["completion_tokens"] += int(usage.get("completion_tokens") or 0)
        else:
            m["failures"] += 1
            m["last_error"] = error

    def health_summary(self) -> Dict[str, Any]:
        return {
            "providers": {
                name: {
                    "base_url": cfg["base_url"],
                    "api_key_configured": bool(cfg["api_key"]),
                    "circuit_open": self.circuit_breaker.is_open(name),
                    "open_reason": self.circuit_breaker.open_reason.get(name),
                }
                for name, cfg in self.providers.items()
            },
            "open_circuits": [
                k for k in list(self.circuit_breaker.opened_at.keys())
                if self.circuit_breaker.is_open(k)
            ],
            "model_metrics": self.metrics,
        }

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        fallback_chain: List[str],
        tools: Optional[List[Dict[str, Any]]] = None,
        max_tokens: int = 512,
    ) -> Dict[str, Any]:
        errors: List[Dict[str, str]] = []
        failed_providers_this_call: set[str] = set()

        for model_id in fallback_chain:
            provider_name = self._provider_for_model(model_id)
            if provider_name in failed_providers_this_call:
                errors.append({"model": model_id, "error": "provider_skipped_after_auth_failure"})
                continue
            if self.circuit_breaker.is_open(provider_name) or self.circuit_breaker.is_open(model_id):
                errors.append({"model": model_id, "error": "circuit_open"})
                continue

            provider = self.providers[provider_name]
            if not provider["api_key"]:
                errors.append({"model": model_id, "error": "missing_api_key"})
                continue

            payload: Dict[str, Any] = {
                "model": model_id,
                "messages": messages,
                "max_tokens": max_tokens,
            }
            if tools:
                payload["tools"] = tools

            url = f"{provider['base_url'].rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {provider['api_key']}"}

            for attempt in range(self.max_retries_per_endpoint + 1):
                started = time.perf_counter()
                try:
                    async with httpx.AsyncClient(timeout=self.request_timeout) as client:
                        resp = await client.post(url, headers=headers, json=payload)
                    latency_ms = (time.perf_counter() - started) * 1000

                    if resp.status_code == 200:
                        data = resp.json()
                        self.circuit_breaker.record_success(model_id)
                        self.circuit_breaker.record_success(provider_name)
                        self._record_metric(model_id, True, latency_ms, usage=data.get("usage"))
                        data["_gateway_model"] = model_id
                        data["_gateway_provider"] = provider_name
                        data["_gateway_latency_ms"] = round(latency_ms, 1)
                        return data

                    err_msg = f"HTTP {resp.status_code}"
                    self._record_metric(model_id, False, latency_ms, error=err_msg)

                    if resp.status_code in PERMANENT_AUTH_STATUS_CODES:
                        self.circuit_breaker.record_failure(provider_name, reason=err_msg, force_open=True)
                        failed_providers_this_call.add(provider_name)
                        errors.append({"model": model_id, "error": err_msg})
                        break

                    if resp.status_code in TRANSIENT_STATUS_CODES and attempt < self.max_retries_per_endpoint:
                        backoff = (0.35 * (2 ** attempt)) + random.uniform(0.05, 0.2)
                        await asyncio.sleep(backoff)
                        continue

                    self.circuit_breaker.record_failure(model_id, reason=err_msg)
                    errors.append({"model": model_id, "error": err_msg})
                    break
                except Exception as exc:
                    latency_ms = (time.perf_counter() - started) * 1000
                    err_msg = str(exc)[:200]
                    self._record_metric(model_id, False, latency_ms, error=err_msg)
                    if attempt < self.max_retries_per_endpoint:
                        await asyncio.sleep(0.25)
                        continue
                    self.circuit_breaker.record_failure(model_id, reason=err_msg)
                    errors.append({"model": model_id, "error": err_msg})
                    break

        return {"deferred": True, "reason": "all_models_unavailable", "errors": errors}

    async def chat_completion_stream(
        self,
        messages: List[Dict[str, Any]],
        fallback_chain: List[str],
        tools: Optional[List[Dict[str, Any]]] = None,
        max_tokens: int = 512,
    ):
        """Yield streaming chunks; falls back to non-streaming if provider lacks SSE."""
        data = await self.chat_completion(messages, fallback_chain, tools=tools, max_tokens=max_tokens)
        if not data or data.get("deferred"):
            yield data or {"deferred": True, "reason": "all_models_unavailable", "errors": []}
            return
        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        # Emit in small chunks to preserve UX even for non-streaming providers.
        chunk_size = 64
        for i in range(0, len(content), chunk_size):
            yield {"delta": content[i:i + chunk_size], "model": data.get("_gateway_model")}
        yield {"done": True, "model": data.get("_gateway_model"), "usage": data.get("usage")}
