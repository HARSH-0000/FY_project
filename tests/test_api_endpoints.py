"""
End-to-End FastAPI endpoint tests for /api/research and /api/research/stream
Testing context-aware query resolution and follow-up flow.
"""

import sys
sys.path.insert(0, '.')
import json
from fastapi.testclient import TestClient
from app.main import app
from app.services.conversation_service import conversation_service

client = TestClient(app)


def test_api_create_research_followup_flow():
    """Test full non-streaming request lifecycle with follow-up."""
    conv_id = "test_api_thread_1"
    conversation_service.clear_history(conv_id)

    # First Turn: Initial economic question
    res1 = client.post(
        "/api/research",
        json={
            "query": "Explain the influence of Middle East conflicts on GDP growth.",
            "conversation_id": conv_id,
            "bypass_cache": True
        }
    )
    assert res1.status_code == 200, f"Initial query failed: {res1.text}"
    data1 = res1.json()
    assert data1["route"] in ["SIMPLE", "COMPLEX", "VERIFICATION"]
    assert "answer" in data1

    # Second Turn: Follow-up query "Explain in detail."
    # The client does NOT provide conversation_history in payload; backend retrieves it via conversation_id
    res2 = client.post(
        "/api/research",
        json={
            "query": "Explain in detail.",
            "conversation_id": conv_id,
            "bypass_cache": True
        }
    )
    assert res2.status_code == 200, f"Follow-up query failed with status {res2.status_code}: {res2.text}"
    data2 = res2.json()
    # It must NOT be rejected with 400 INVALID_QUERY_DOMAIN!
    assert data2.get("original_query") == "Explain in detail."
    assert "resolved_query" in data2
    assert "middle east" in data2["resolved_query"].lower() or "gdp" in data2["resolved_query"].lower()

    conversation_service.clear_history(conv_id)
    print("✅ Non-streaming API follow-up flow PASSED")


def test_api_stream_research_followup_flow():
    """Test full streaming SSE request lifecycle with follow-up."""
    conv_id = "test_api_stream_thread_1"
    conversation_service.clear_history(conv_id)

    # Seed first turn in conversation service
    conversation_service.add_turn(conv_id, "user", "Explain the influence of Middle East conflicts on GDP growth.")
    conversation_service.add_turn(conv_id, "assistant", "Middle East conflicts affect GDP growth through oil supply shocks.")

    # Second Turn: Stream "Explain in detail."
    res = client.post(
        "/api/research/stream",
        json={
            "query": "Explain in detail.",
            "conversation_id": conv_id,
            "bypass_cache": True
        }
    )
    assert res.status_code == 200
    events = [line for line in res.text.split("\n\n") if line.startswith("data:")]
    assert len(events) > 0

    # Parse events
    event_types = []
    error_message = None
    resolved_query = None

    for ev in events:
        payload = json.loads(ev[5:].strip())
        event_types.append(payload.get("type"))
        if payload.get("type") == "error":
            error_message = payload.get("message")
        if payload.get("type") == "result":
            resolved_query = payload.get("data", {}).get("resolved_query")

    # MUST NOT contain INVALID_QUERY_DOMAIN error!
    assert error_message is None, f"Streaming returned error: {error_message}"
    assert "chunk" in event_types or "result" in event_types
    if resolved_query:
        assert "middle east" in resolved_query.lower() or "gdp" in resolved_query.lower()

    conversation_service.clear_history(conv_id)
    print("✅ Streaming API follow-up flow PASSED")


def test_api_unrelated_query_blocked():
    """Test that genuinely unrelated queries are properly rejected with 400."""
    res = client.post(
        "/api/research",
        json={
            "query": "give python code for binary search",
            "conversation_id": "test_unrelated_thread",
            "bypass_cache": True
        }
    )
    assert res.status_code == 400
    err = res.json()
    assert err["detail"]["error"] == "INVALID_QUERY_DOMAIN"
    print("✅ Unrelated query blocking PASSED")


def test_api_ambiguous_empty_conversation_clarification():
    """Test that ambiguous fragment with no history returns clarification."""
    res = client.post(
        "/api/research",
        json={
            "query": "Explain in detail.",
            "conversation_id": "test_empty_clarification_thread",
            "bypass_cache": True
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["route"] == "CLARIFICATION"
    assert data["requires_clarification"] is True
    print("✅ Ambiguous empty conversation clarification PASSED")


if __name__ == "__main__":
    print("=" * 80)
    print("RUNNING FASTAPI ENDPOINT TESTS")
    print("=" * 80)
    test_api_unrelated_query_blocked()
    test_api_ambiguous_empty_conversation_clarification()
    test_api_stream_research_followup_flow()
    test_api_create_research_followup_flow()
    print("=" * 80)
    print("ALL API ENDPOINT TESTS PASSED")
    print("=" * 80)
