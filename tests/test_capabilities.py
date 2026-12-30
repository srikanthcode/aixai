"""Tests for the model capability verification engine (spec Section 9).

Key honesty guarantees:
- Missing API key -> "blocked", NEVER a fabricated pass.
- Real responses -> pass/fail based on observed behavior only.
- Report separates advertised claims from verified observations.
"""
import asyncio
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.capabilities.verifier import (  # noqa: E402
    CAPABILITY_TESTS,
    STATUS_BLOCKED,
    STATUS_FAIL,
    STATUS_PASS,
    CapabilityVerifier,
)
from app.main import app, capability_verifier, memory  # noqa: E402

client = TestClient(app)


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# Blocking honesty (no credentials in the test environment)
# ---------------------------------------------------------------------------

def test_missing_api_key_reports_blocked_not_pass():
    result = run(capability_verifier.run_test("gpt-6.3-astra", "basic_text"))
    assert result.status == STATUS_BLOCKED
    assert "missing_api_key" in result.detail
    # Latency must be null for a blocked test — nothing was executed
    assert result.latency_ms is None


def test_all_models_block_cleanly_without_credentials():
    from app.main import capability_verifier as cv
    saved = {k: v.get("api_key") for k, v in cv.gateway.providers.items()}
    for v in cv.gateway.providers.values():
        v["api_key"] = ""
    try:
        results = []
        for model in ["gpt-6.3-astra", "st/deepseek-v4.1-flash-free",
                      "cheaperinference/nemotron-3.5-lightning-free"]:
            for test in CAPABILITY_TESTS:
                results.append(run(cv.run_test(model, test)))
    finally:
        for k, v in saved.items():
            cv.gateway.providers[k]["api_key"] = v
    assert all(r.status == STATUS_BLOCKED for r in results)
    assert not any(r.status == STATUS_PASS for r in results)


# ---------------------------------------------------------------------------
# Test battery execution against a fake provider response
# ---------------------------------------------------------------------------

class FakeGateway:
    """Simulates an OpenAI-compatible endpoint with configurable behavior."""

    def __init__(self, mode: str = "good"):
        self.mode = mode
        self.providers = {"fake": {"base_url": "http://fake", "api_key": "k"}}

        class CB:
            failures = {}
            failure_threshold = 3

            @staticmethod
            def is_open(key):
                return False

        self.circuit_breaker = CB()

    def _provider_for_model(self, model_id):
        return "fake"

    async def chat_completion(self, messages, fallback_chain, tools=None, max_tokens=256):
        user_msg = messages[-1]["content"] if messages else ""
        all_text = " ".join(
            m.get("content", "") for m in messages if isinstance(m.get("content"), str)
        )
        msg = {"role": "assistant", "content": ""}

        if tools:
            if self.mode == "good":
                msg["tool_calls"] = [{
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "get_verified_revenue", "arguments": "{}"},
                }]
            else:
                msg["content"] = "I cannot call tools."
        elif "AIXPHONIC_OK" in user_msg:
            msg["content"] = "AIXPHONIC_OK" if self.mode == "good" else "OK"
        elif "BANANA" in user_msg:
            msg["content"] = "BANANA BANANA BANANA" if self.mode == "good" else "banana once"
        elif "JSON" in user_msg or "json" in user_msg.lower():
            msg["content"] = ('{"status": "ok", "code": 200}' if self.mode == "good"
                              else "The status is ok (not JSON).")
        elif "ALPHA-7741" in all_text:
            msg["content"] = "ALPHA-7741" if self.mode == "good" else "I forgot."
        elif "Count from 1" in user_msg:
            if self.mode != "good":
                return {"choices": [], "_gateway_model": fallback_chain[0]}
            msg["content"] = "1 2 3 4 5"
        else:
            msg["content"] = "1 2 3 4 5"

        return {"choices": [{"message": msg}], "_gateway_model": fallback_chain[0]}


def _fresh_verifier(mode="good"):
    class Mem:
        def __init__(self):
            self.store = {}

        def set(self, cat, key, value):
            self.store[(cat, key)] = value

        def list_category(self, cat):
            return [{"key": k, "value": v} for (c, k), v in self.store.items() if c == cat]

        def get(self, cat, key):
            return self.store.get((cat, key))

    mem = Mem()
    return CapabilityVerifier(gateway=FakeGateway(mode), memory=mem), mem


def test_battery_passes_against_good_provider():
    verifier, _ = _fresh_verifier("good")
    results = run(verifier.verify_model("fake/good-model"))
    by_test = {r.test: r for r in results}
    assert set(by_test.keys()) == set(CAPABILITY_TESTS)
    assert all(r.status == STATUS_PASS for r in results), {
        t: (r.status, r.detail) for t, r in by_test.items()
    }
    # Latency measured for executed tests
    assert all(r.latency_ms is not None for r in results)


def test_battery_fails_against_bad_provider():
    verifier, _ = _fresh_verifier("bad")
    results = run(verifier.verify_model("fake/bad-model"))
    by_test = {r.test: r.status for r in results}
    # The fake misbehaves on every probe -> every executed test must fail
    assert all(s == STATUS_FAIL for s in by_test.values()), by_test


def test_verdict_and_persistence():
    verifier, mem = _fresh_verifier("good")
    run(verifier.verify_model("fake/v1"))
    verdict = mem.get("model_capabilities", "fake/v1::_verdict")
    assert verdict is not None and verdict["verdict"] == "verified"

    verifier2, mem2 = _fresh_verifier("bad")
    run(verifier2.verify_model("fake/v2"))
    assert mem2.get("model_capabilities", "fake/v2::_verdict")["verdict"] == "partial"


def test_report_separates_advertised_from_verified():
    verifier, _ = _fresh_verifier("good")
    run(verifier.verify_model("fake/rep"))
    report = verifier.report()
    assert report["note"].startswith("advertised")
    model_entry = next(m for m in report["models"] if m["model"] == "fake/rep")
    assert model_entry["verdict"] == "verified"
    assert model_entry["verified_tests"]["basic_text"] == STATUS_PASS
    assert model_entry["last_tested_at"] is not None


def test_circuit_open_blocks_without_calls():
    verifier, _ = _fresh_verifier("good")
    # Force the circuit open
    verifier.gateway.circuit_breaker.is_open = lambda key: True
    result = run(verifier.run_test("fake/x", "basic_text"))
    assert result.status == STATUS_BLOCKED
    assert "circuit_open" in result.detail


# ---------------------------------------------------------------------------
# HTTP surface
# ---------------------------------------------------------------------------

def test_verify_endpoint_returns_honest_blocked_summary():
    resp = client.post("/v1/models/verify", json={
        "models": ["gpt-6.3-astra"],
        "tests": ["basic_text", "json_output"],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["blocked"] == 2
    assert data["summary"]["pass"] == 0
    assert all(r["status"] == "blocked" for r in data["results"])


def test_capabilities_report_endpoint():
    resp = client.get("/v1/models/capabilities")
    assert resp.status_code == 200
    data = resp.json()
    assert "note" in data and "models" in data
    # The verify endpoint above stored blocked results for gpt-6.3-astra
    entry = next((m for m in data["models"] if m["model"] == "gpt-6.3-astra"), None)
    assert entry is not None
    assert entry["verdict"] in ("unverified_missing_credentials", "never_tested",
                                "partial", "verified")
