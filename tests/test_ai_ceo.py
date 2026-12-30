"""Tests for the AI CEO three-brain architecture, language intelligence,
intent detection, and persistent conversation memory."""
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.ceo.intent import (  # noqa: E402
    INTENT_BUILD,
    INTENT_EMERGENCY_STOP,
    INTENT_MEMORY,
    INTENT_RESEARCH,
    INTENT_REVENUE,
    INTENT_STATUS_REPORT,
    INTENT_UNKNOWN,
    detect_intent,
)
from app.ceo.language import detect_language, local_reply, reply_language  # noqa: E402
from app.main import STATE, app  # noqa: E402

client = TestClient(app)


# ---------------------------------------------------------------------------
# Language intelligence (Tamil / English / mixed)
# ---------------------------------------------------------------------------

def test_detect_english():
    lang = detect_language("Research trending AI products we can build")
    assert lang.language == "en"
    assert lang.is_english and not lang.is_tamil


def test_detect_tamil():
    lang = detect_language("இன்னைக்கு நம்ம நிறுவன நிலைமை எப்படி இருக்கு?")
    assert lang.language == "ta"
    assert lang.is_tamil and not lang.is_english


def test_detect_mixed_tanglish():
    lang = detect_language("இன்னைக்கு நம்ம company growth எப்படி இருக்கு?")
    assert lang.language == "ta-en"
    assert lang.is_tamil and lang.is_english


def test_reply_language_prefers_founder_preference():
    assert reply_language("ta", "en") == "en"
    assert reply_language("en", None) == "en"
    assert reply_language("ta-en", None) == "ta-en"


def test_local_reply_available_in_all_languages():
    for lang in ("en", "ta", "ta-en"):
        msg = local_reply("model_unavailable", lang)
        assert len(msg) > 20
    assert local_reply("model_unavailable", "xx") == local_reply("model_unavailable", "en")


# ---------------------------------------------------------------------------
# Intent detection (natural instructions, no rigid syntax)
# ---------------------------------------------------------------------------

def test_intent_research_english_and_tamil():
    assert detect_intent("Research which AI products are trending today").name == INTENT_RESEARCH
    assert detect_intent("இன்னைக்கு trending என்ன research பண்ணு").name == INTENT_RESEARCH


def test_intent_build_and_revenue():
    assert detect_intent("Build a new product within my budget").name == INTENT_BUILD
    assert detect_intent("இன்னைக்கு revenue எவ்வளவு வந்தது").name == INTENT_REVENUE


def test_intent_status_and_unknown():
    assert detect_intent("How is company growth today?").name == INTENT_STATUS_REPORT
    assert detect_intent("purple monkey dishwasher").name == INTENT_UNKNOWN


def test_intent_emergency_stop_and_memory():
    stop = detect_intent("Stop everything right now")
    assert stop.name == INTENT_EMERGENCY_STOP

    mem = detect_intent("Remember that budget limit is 50000 INR")
    assert mem.name == INTENT_MEMORY
    assert mem.memory_key == "budget_limit"
    assert "50000" in mem.memory_value


# ---------------------------------------------------------------------------
# /v1/ceo/converse — full three-brain flow
# ---------------------------------------------------------------------------

def test_converse_creates_real_tasks_for_research():
    STATE["emergency_stop"] = False
    before = len(STATE["tasks"])
    resp = client.post(
        "/v1/ceo/converse",
        json={"instruction": "Research trending AI products we can build quickly", "session_id": "t1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == INTENT_RESEARCH
    assert data["detected_language"] == "en"
    assert len(data["tasks_created"]) == 3
    assert len(STATE["tasks"]) == before + 3
    # Tasks must be delegated to real employees with dependencies
    task = data["tasks_created"][0]
    assert task["assigned_to"] is not None
    assert task["status"] in {"queued", "completed", "deferred", "blocked", "awaiting_approval", "error"}
    assert data["tasks_created"][1]["depends_on"] == [task["id"]]
    # brain trace must show all three brains ran
    trace = " ".join(data["brain_trace"])
    assert "A:" in trace and "B:" in trace and "C:" in trace
    assert data["reply"]  # non-empty reply


def test_converse_tamil_gets_tamil_reply_and_mixed_understanding():
    resp = client.post(
        "/v1/ceo/converse",
        json={"instruction": "இன்னைக்கு நம்ம company growth எப்படி இருக்கு?", "session_id": "t2"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected_language"] == "ta-en"
    # Status replies are composed from verified records without a model
    assert data["intent"] == INTENT_STATUS_REPORT
    assert data["model_used"] is None
    assert "Verified revenue" in data["reply"] or "verified" in data["reply"].lower()


def test_converse_status_report_uses_verified_records_only():
    STATE["verified_revenue_inr"] = 1234.5
    resp = client.post("/v1/ceo/converse", json={"instruction": "What is our revenue status?"})
    data = resp.json()
    assert "1234.50" in data["reply"]
    assert data["deferred"] is False


def test_converse_unknown_asks_clarification_in_tamil():
    resp = client.post("/v1/ceo/converse", json={"instruction": "ஃப்ளர்ப் கிரம்பல் விஷயம்"})
    data = resp.json()
    assert data["clarification_needed"] is True
    # Tamil script in the clarification reply
    assert any("\u0B80" <= ch <= "\u0BFF" for ch in data["reply"])


def test_converse_memory_write_updates_founder_preferences():
    resp = client.post(
        "/v1/ceo/converse",
        json={"instruction": "Remember that reporting frequency is daily", "session_id": "t3"},
    )
    data = resp.json()
    assert data["intent"] == INTENT_MEMORY
    assert data["tasks_created"] == []
    stored = client.get("/v1/memory/founder_preferences").json()
    assert any(i["key"] == "reporting_frequency" and i["value"] == "daily" for i in stored)


def test_emergency_stop_blocks_new_tasks_but_not_answers():
    client.post("/v1/emergency-stop", json={"active": True})
    resp = client.post("/v1/ceo/converse", json={"instruction": "Build a new SaaS product"})
    data = resp.json()
    assert data["tasks_created"] == []
    assert "Emergency stop" in data["reply"]
    # Status questions still answered while stopped
    resp2 = client.post("/v1/ceo/converse", json={"instruction": "How is our status today?"})
    assert resp2.json()["clarification_needed"] is False or resp2.json()["reply"]
    client.post("/v1/emergency-stop", json={"active": False})


def test_conversation_history_is_persistent():
    client.post(
        "/v1/ceo/converse",
        json={"instruction": "Show me a status report", "session_id": "persist-1"},
    )
    history = client.get("/v1/ceo/conversations/persist-1").json()
    roles = [h["role"] for h in history]
    assert "founder" in roles and "ai_ceo" in roles
    assert len(history) >= 2


def test_strategy_endpoint_returns_deterministic_analysis():
    resp = client.get("/v1/ceo/strategy")
    assert resp.status_code == 200
    data = resp.json()
    assert "snapshot" in data and "analysis" in data
    assert isinstance(data["analysis"]["findings"], list)
    assert isinstance(data["analysis"]["opportunities"], list)
    # Priority must be derived from verified revenue, not invented
    if data["snapshot"]["verified_revenue_inr"] <= 0:
        assert data["analysis"]["priority"] == "high"
