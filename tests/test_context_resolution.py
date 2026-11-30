"""
Automated tests for IRIUM context-aware query resolution, domain validation,
conversation state persistence, and isolation (Scenarios 1-12).
"""

import sys
sys.path.insert(0, '.')
import asyncio
from unittest.mock import patch, AsyncMock

try:
    import pytest
except ImportError:
    class DummyMark:
        @staticmethod
        def asyncio(f):
            return f
    class pytest:
        mark = DummyMark
from app.services.query_resolver import query_resolver, QueryIntent, ResolvedQuery
from app.services.query_validator import query_validator
from app.services.conversation_service import conversation_service
from app.schemas.research import ResearchRequest
from app.api.routes.research import get_effective_conversation_history, create_research
from fastapi import HTTPException


@pytest.mark.asyncio
async def test_1_basic_follow_up():
    """
    TEST 1: Basic follow-up
    First message: 'Explain the influence of Middle East conflicts on GDP growth.'
    Second message: 'Explain in detail.'
    Expected: Resolves to previous economic topic and passes domain validation.
    """
    history = [
        {"role": "user", "content": "Explain the influence of Middle East conflicts on GDP growth."},
        {"role": "assistant", "content": "Middle East conflicts impact GDP growth through oil supply shocks..."}
    ]
    query = "Explain in detail."

    resolution = await query_resolver.resolve_query(query, conversation_history=history)
    assert resolution.intent == QueryIntent.FOLLOW_UP
    assert not resolution.requires_clarification
    assert "middle east" in resolution.resolved_query.lower() or "gdp" in resolution.resolved_query.lower()

    validation = await query_validator.validate_query(query, resolved_query=resolution.resolved_query)
    assert validation["is_valid"] is True


@pytest.mark.asyncio
async def test_2_short_follow_up():
    """
    TEST 2: Short follow-up
    Previous: 'Explain inflation.'
    Current: 'Why?'
    Expected: Resolve the question using the prior context if meaning can be determined.
    """
    history = [
        {"role": "user", "content": "Explain inflation."},
        {"role": "assistant", "content": "Inflation is the rate at which general price levels rise..."}
    ]
    query = "Why?"

    resolution = await query_resolver.resolve_query(query, conversation_history=history)
    assert resolution.intent == QueryIntent.FOLLOW_UP
    assert "inflation" in resolution.resolved_query.lower()

    validation = await query_validator.validate_query(query, resolved_query=resolution.resolved_query)
    assert validation["is_valid"] is True


@pytest.mark.asyncio
async def test_3_contextual_follow_up():
    """
    TEST 3: Contextual follow-up
    Previous: 'Analyze the impact of oil prices on inflation.'
    Current: 'Give me an example.'
    Expected: Generate a standalone query preserving the economic context.
    """
    history = [
        {"role": "user", "content": "Analyze the impact of oil prices on inflation."},
        {"role": "assistant", "content": "Rising oil prices increase production and transportation costs..."}
    ]
    query = "Give me an example."

    resolution = await query_resolver.resolve_query(query, conversation_history=history)
    assert resolution.intent == QueryIntent.FOLLOW_UP
    assert not resolution.requires_clarification
    assert "oil" in resolution.resolved_query.lower() or "inflation" in resolution.resolved_query.lower()

    validation = await query_validator.validate_query(query, resolved_query=resolution.resolved_query)
    assert validation["is_valid"] is True


@pytest.mark.asyncio
async def test_4_related_new_question():
    """
    TEST 4: Related new question
    Previous: 'Explain RBI monetary policy.'
    Current: 'What about bond yields?'
    Expected: Recognize the related economics and financial context.
    """
    history = [
        {"role": "user", "content": "Explain RBI monetary policy."},
        {"role": "assistant", "content": "The Reserve Bank of India regulates interest rates and liquidity..."}
    ]
    query = "What about bond yields?"

    resolution = await query_resolver.resolve_query(query, conversation_history=history)
    assert resolution.intent == QueryIntent.FOLLOW_UP
    assert "bond yield" in resolution.resolved_query.lower() or "yields" in resolution.resolved_query.lower()

    validation = await query_validator.validate_query(query, resolved_query=resolution.resolved_query)
    assert validation["is_valid"] is True


@pytest.mark.asyncio
async def test_5_unrelated_new_query():
    """
    TEST 5: Unrelated new query
    Previous: 'Explain GDP growth.'
    Current: 'Write a Python sorting algorithm.'
    Expected: Treat it as a new independent query and preserve existing domain policy (blocked).
    """
    history = [
        {"role": "user", "content": "Explain GDP growth."},
        {"role": "assistant", "content": "GDP growth measures the annualized increase in economic output..."}
    ]
    query = "Write a Python sorting algorithm."

    resolution = await query_resolver.resolve_query(query, conversation_history=history)
    assert resolution.intent in [QueryIntent.NEW_QUERY, QueryIntent.UNRELATED]
    # Critical requirement: MUST NOT inherit GDP growth
    assert "gdp" not in resolution.resolved_query.lower()
    assert resolution.resolved_query.strip() == query.strip()

    validation = await query_validator.validate_query(query, resolved_query=resolution.resolved_query)
    assert validation["is_valid"] is False


@pytest.mark.asyncio
async def test_6_empty_conversation():
    """
    TEST 6: Empty conversation
    Current: 'Explain in detail.'
    Expected: Ask which topic the user wants explained.
    """
    query = "Explain in detail."

    resolution = await query_resolver.resolve_query(query, conversation_history=[])
    assert resolution.intent == QueryIntent.AMBIGUOUS_CLARIFICATION
    assert resolution.requires_clarification is True
    assert resolution.clarification_question is not None
    assert len(resolution.clarification_question) > 0


@pytest.mark.asyncio
async def test_7_conversation_isolation():
    """
    TEST 7: Conversation isolation
    Conversation A: 'Explain GDP growth.'
    Conversation B: 'Explain in detail.'
    Expected: Conversation B must not inherit the topic from conversation A.
    """
    conv_a_id = "test_conv_isolation_A"
    conv_b_id = "test_conv_isolation_B"

    conversation_service.clear_history(conv_a_id)
    conversation_service.clear_history(conv_b_id)

    # Conv A records a turn
    conversation_service.add_turn(conv_a_id, "user", "Explain GDP growth.")
    conversation_service.add_turn(conv_a_id, "assistant", "GDP growth represents the rate of economic expansion.")

    # Conv B has no turns
    history_b = conversation_service.get_history(conv_b_id)
    assert len(history_b) == 0

    # Resolving for Conv B must NOT inherit Conv A's topic
    resolution_b = await query_resolver.resolve_query("Explain in detail.", conversation_history=history_b)
    assert resolution_b.requires_clarification is True
    assert "gdp" not in resolution_b.resolved_query.lower()

    # Clean up
    conversation_service.clear_history(conv_a_id)
    conversation_service.clear_history(conv_b_id)


@pytest.mark.asyncio
async def test_8_domain_guardrail_regression():
    """
    TEST 8: Domain guardrail regression
    Send several genuinely unrelated independent queries.
    Expected: They remain blocked according to the existing domain policy.
    """
    unrelated_queries = [
        "recipe for chocolate pizza",
        "who won the 2022 football world cup",
        "how to create a binary search tree in java",
        "write a python script to reverse a linked list"
    ]

    for q in unrelated_queries:
        resolution = await query_resolver.resolve_query(q, conversation_history=[])
        assert resolution.resolved_query.strip() == q.strip()
        validation = await query_validator.validate_query(q, resolved_query=resolution.resolved_query)
        assert validation["is_valid"] is False, f"Query '{q}' should have been rejected by guardrails"


@pytest.mark.asyncio
async def test_9_llm_resolution_failure():
    """
    TEST 9: LLM resolution failure
    Simulate an LLM timeout, malformed JSON, or parsing error.
    Expected: Handle the error safely. Do not silently classify ambiguous message as supported or fabricate context.
    """
    history = [
        {"role": "user", "content": "Explain the influence of Middle East conflicts on GDP growth."},
        {"role": "assistant", "content": "Conflicts affect oil supply and trade routes..."}
    ]

    with patch("app.services.query_resolver.llm_service.invoke", side_effect=RuntimeError("Simulated LLM Timeout")):
        # Case A: Follow-up with history -> Safe deterministic fallback resolves using prior topic
        res_followup = await query_resolver.resolve_query("Explain in detail.", conversation_history=history)
        assert res_followup.intent == QueryIntent.FOLLOW_UP
        assert not res_followup.requires_clarification
        assert "middle east" in res_followup.resolved_query.lower() or "gdp" in res_followup.resolved_query.lower()

        # Case B: Ambiguous fragment with NO history -> Safely requires clarification
        res_empty = await query_resolver.resolve_query("Explain in detail.", conversation_history=[])
        assert res_empty.requires_clarification is True

        # Case C: Unrelated query with history -> Does NOT fabricate context
        res_unrelated = await query_resolver.resolve_query("Write a python sorting algorithm.", conversation_history=history)
        assert res_unrelated.intent == QueryIntent.NEW_QUERY
        assert "gdp" not in res_unrelated.resolved_query.lower()
        assert res_unrelated.resolved_query == "Write a python sorting algorithm."


@pytest.mark.asyncio
async def test_10_existing_functionality():
    """
    TEST 10: Existing functionality
    Verify that ordinary standalone finance queries pass domain validation.
    """
    finance_queries = [
        "What is EBITDA?",
        "Calculate compound interest for 10000 at 5% for 3 years",
        "What is the current RBI repo rate?",
        "Compare HDFC and ICICI banks"
    ]

    for q in finance_queries:
        resolution = await query_resolver.resolve_query(q, conversation_history=[])
        assert resolution.intent == QueryIntent.NEW_QUERY
        assert not resolution.requires_clarification
        validation = await query_validator.validate_query(q, resolved_query=resolution.resolved_query)
        assert validation["is_valid"] is True, f"Finance query '{q}' should have been accepted"


@pytest.mark.asyncio
async def test_11_conversation_persistence():
    """
    TEST 11: Conversation persistence
    Send two requests to the backend using the same conversation_id.
    Expected: The second request can access the first request's conversation context.
    """
    conv_id = "test_persistence_thread_1"
    conversation_service.clear_history(conv_id)

    # First turn
    q1 = "Explain the influence of Middle East conflicts on GDP growth."
    a1 = "Middle East conflicts influence global economic growth primarily via energy price shocks."
    conversation_service.add_turn(conv_id, "user", q1)
    conversation_service.add_turn(conv_id, "assistant", a1)

    # Second turn arrives with ONLY conversation_id (no conversation_history in payload)
    req2 = ResearchRequest(query="Explain in detail.", conversation_id=conv_id)
    history2 = get_effective_conversation_history(req2, user=None, db=None, conversation_id=conv_id)
    assert len(history2) == 2
    assert history2[0]["content"] == q1

    # Resolve using retrieved history
    res2 = await query_resolver.resolve_query(req2.query, conversation_history=history2)
    assert res2.intent == QueryIntent.FOLLOW_UP
    assert "gdp" in res2.resolved_query.lower() or "middle east" in res2.resolved_query.lower()

    val2 = await query_validator.validate_query(req2.query, resolved_query=res2.resolved_query)
    assert val2["is_valid"] is True

    conversation_service.clear_history(conv_id)


@pytest.mark.asyncio
async def test_12_new_conversation_isolation():
    """
    TEST 12: New conversation isolation
    Start a new conversation after completing a financial research query.
    Expected: The new conversation begins without unrelated inherited context.
    """
    conv_1 = "test_thread_completed_research"
    conv_2 = "test_thread_brand_new"

    conversation_service.clear_history(conv_1)
    conversation_service.clear_history(conv_2)

    # Thread 1 completed research
    conversation_service.add_turn(conv_1, "user", "Explain RBI monetary policy.")
    conversation_service.add_turn(conv_1, "assistant", "RBI monetary policy dictates repo rate and cash reserve ratio.")

    # Thread 2 is brand new
    req_new = ResearchRequest(query="Explain in detail.", conversation_id=conv_2)
    history_new = get_effective_conversation_history(req_new, user=None, db=None, conversation_id=conv_2)
    assert len(history_new) == 0

    res_new = await query_resolver.resolve_query(req_new.query, conversation_history=history_new)
    assert res_new.requires_clarification is True
    assert "rbi" not in res_new.resolved_query.lower()

    conversation_service.clear_history(conv_1)
    conversation_service.clear_history(conv_2)


async def run_all_tests():
    print("=" * 80)
    print("RUNNING CONTEXT-AWARE QUERY RESOLUTION & DOMAIN VALIDATION TESTS (1-12)")
    print("=" * 80)

    tests = [
        ("TEST 1: Basic follow-up", test_1_basic_follow_up),
        ("TEST 2: Short follow-up", test_2_short_follow_up),
        ("TEST 3: Contextual follow-up", test_3_contextual_follow_up),
        ("TEST 4: Related new question", test_4_related_new_question),
        ("TEST 5: Unrelated new query", test_5_unrelated_new_query),
        ("TEST 6: Empty conversation", test_6_empty_conversation),
        ("TEST 7: Conversation isolation", test_7_conversation_isolation),
        ("TEST 8: Domain guardrail regression", test_8_domain_guardrail_regression),
        ("TEST 9: LLM resolution failure", test_9_llm_resolution_failure),
        ("TEST 10: Existing functionality", test_10_existing_functionality),
        ("TEST 11: Conversation persistence", test_11_conversation_persistence),
        ("TEST 12: New conversation isolation", test_12_new_conversation_isolation),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            print(f"\nRunning {name}...")
            await test_func()
            print(f"✅ {name} PASSED")
            passed += 1
        except Exception as e:
            import traceback
            print(f"❌ {name} FAILED: {e}")
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("=" * 80)
    if failed > 0:
        exit(1)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
