import time
import os
from typing import Any, Dict, List, Optional
import httpx


class CircuitBreaker:
    """Tracks provider/model failures and temporarily opens the circuit."""

    def __init__(self, failure_threshold: int = 3, recovery_seconds: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_seconds = recovery_seconds
        self.failures: Dict[str, int] = {}
        self.opened_at: Dict[str, float] = {}

    def is_open(self, key: str) -> bool:
        if key not in self.opened_at:
            return False
        if time.time() - self.opened_at[key] >= self.recovery_seconds:
            del self.opened_at[key]
            self.failures[key] = 0
            return False
        return True

    def record_failure(self, key: str) -> None:
        self.failures[key] = self.failures.get(key, 0) + 1
        if self.failures[key] >= self.failure_threshold:
            self.opened_at[key] = time.time()

    def record_success(self, key: str) -> None:
        self.failures[key] = 0
        self.opened_at.pop(key, None)


class ModelGateway:
    """OpenAI-compatible gateway with automatic fallback and circuit breaking."""

    def __init__(self):
        self.circuit_breaker = CircuitBreaker()
        self.providers = {
            "astra_gateway": {
                "base_url": os.getenv("ASTRA_BASE_URL", "https://bansos.gratis/v1"),
                "api_key": os.getenv("ASTRA_API_KEY", ""),
            },
            "supertoken": {
                "base_url": os.getenv("SUPERTOKEN_BASE_URL", "https://std.ai.id/v1"),
                "api_key": os.getenv("SUPERTOKEN_API_KEY", ""),
            },
            "fallback_gateway": {
                "base_url": os.getenv("FALLBACK_BASE_URL", "https://www.freeai.com/api/v1"),
                "api_key": os.getenv("FALLBACK_API_KEY", ""),
            },
        }

    def _provider_for_model(self, model_id: str) -> str:
        if model_id == "gpt-6.3-astra":
            return "astra_gateway"
        if model_id.startswith("st/"):
            return "supertoken"
        return "fallback_gateway"

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        fallback_chain: List[str],
        tools: Optional[List[Dict[str, Any]]] = None,
        max_tokens: int = 512,
    ) -> Dict[str, Any]:
        errors: List[Dict[str, str]] = []
        for model_id in fallback_chain:
            provider_name = self._provider_for_model(model_id)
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

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        f"{provider['base_url']}/chat/completions",
                        headers={"Authorization": f"Bearer {provider['api_key']}"},
                        json=payload,
                    )
                if resp.status_code == 200:
                    self.circuit_breaker.record_success(model_id)
                    self.circuit_breaker.record_success(provider_name)
                    data = resp.json()
                    data["_gateway_model"] = model_id
                    data["_gateway_provider"] = provider_name
                    return data
                self.circuit_breaker.record_failure(model_id)
                errors.append({"model": model_id, "error": f"HTTP {resp.status_code}"})
            except Exception as exc:
                self.circuit_breaker.record_failure(model_id)
                errors.append({"model": model_id, "error": str(exc)})

        return {"deferred": True, "reason": "all_models_unavailable", "errors": errors}
