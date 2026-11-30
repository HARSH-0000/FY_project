"""Unit tests for safe semantic-cache eligibility and conversation scoping."""

from app.services.semantic_cache import SemanticCacheService


def test_context_fingerprint_ignores_the_current_user_turn():
    previous_turns = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
    ]
    history_a = previous_turns + [
        {"role": "user", "content": "Explain monetary policy in simple terms."}
    ]
    history_b = previous_turns + [
        {"role": "user", "content": "Describe monetary policy simply."}
    ]

    fingerprint_a = SemanticCacheService.build_context_fingerprint(
        history_a,
        current_query="Explain monetary policy in simple terms.",
        original_query="Explain monetary policy in simple terms.",
        conversation_intent="FOLLOW_UP",
    )
    fingerprint_b = SemanticCacheService.build_context_fingerprint(
        history_b,
        current_query="Describe monetary policy simply.",
        original_query="Describe monetary policy simply.",
        conversation_intent="FOLLOW_UP",
    )

    assert fingerprint_a == fingerprint_b


def test_context_fingerprint_isolates_different_prior_conversations():
    first = [{"role": "user", "content": "Explain HDFC Bank's NIM."}]
    second = [{"role": "user", "content": "Explain ICICI Bank's NIM."}]

    first_fingerprint = SemanticCacheService.build_context_fingerprint(
        first, current_query="Compare their NIM.", conversation_intent="FOLLOW_UP"
    )
    second_fingerprint = SemanticCacheService.build_context_fingerprint(
        second, current_query="Compare their NIM.", conversation_intent="FOLLOW_UP"
    )

    assert first_fingerprint != second_fingerprint


def test_standalone_new_query_ignores_unrelated_prior_history():
    prior_history = [
        {"role": "user", "content": "Explain HDFC Bank's net interest margin."},
        {"role": "assistant", "content": "It is the difference ..."},
    ]

    with_unrelated_history = SemanticCacheService.build_context_fingerprint(
        prior_history,
        current_query="What is monetary policy?",
        conversation_intent="NEW_QUERY",
    )
    without_history = SemanticCacheService.build_context_fingerprint(
        [],
        current_query="What is monetary policy?",
        conversation_intent="NEW_QUERY",
    )

    assert with_unrelated_history == without_history == "no-history"


def test_empty_context_has_stable_public_fingerprint():
    assert (
        SemanticCacheService.build_context_fingerprint(
            [], current_query="What is a balance sheet?"
        )
        == "no-history"
    )


def test_volatile_financial_questions_are_not_semantically_cacheable():
    assert not SemanticCacheService.is_cacheable_query(
        "What is the latest HDFC share price?"
    )
    assert not SemanticCacheService.is_cacheable_query(
        "What is the current USD/INR exchange rate?"
    )
    assert not SemanticCacheService.is_cacheable_query(
        "Show me the live price right now."
    )


def test_stable_conceptual_questions_are_semantically_cacheable():
    assert SemanticCacheService.is_cacheable_query(
        "Explain the difference between assets and liabilities."
    )
    assert SemanticCacheService.is_cacheable_query(
        "What is monetary policy and why is it used?"
    )


def test_known_financial_entities_get_separate_signatures():
    hdfc_signature = SemanticCacheService.build_entity_signature(
        "Explain HDFC Bank net interest margin."
    )
    icici_signature = SemanticCacheService.build_entity_signature(
        "Explain ICICI Bank net interest margin."
    )

    assert hdfc_signature != icici_signature


def test_known_financial_entities_get_separate_signatures_for_axis_bank():
    axis_signature = SemanticCacheService.build_entity_signature(
        "Explain Axis Bank net interest margin."
    )
    hdfc_signature = SemanticCacheService.build_entity_signature(
        "Explain HDFC Bank net interest margin."
    )

    assert axis_signature != hdfc_signature


def test_company_name_and_ticker_share_canonical_entity_signature():
    hdfc_bank = SemanticCacheService.build_entity_signature(
        "Explain HDFC Bank net interest margin."
    )
    hdfc_ticker = SemanticCacheService.build_entity_signature(
        "Explain HDFCBANK net interest margin."
    )
    assert hdfc_bank == hdfc_ticker


def test_user_scopes_are_isolated():
    assert SemanticCacheService.build_scope(101) != SemanticCacheService.build_scope(202)
    assert SemanticCacheService.build_scope(None) != SemanticCacheService.build_scope(101)
