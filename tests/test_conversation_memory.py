"""Tests for deterministic first/previous query recall and history merging."""

from app.services.conversation_memory import (
    classify_query_recall_request,
    get_recalled_user_query,
    merge_conversation_history,
    normalize_turn_content,
)


def test_classifies_first_query_requests():
    assert classify_query_recall_request("what was my first query") == "first"
    assert classify_query_recall_request("What was the first question I asked?") == "first"
    assert classify_query_recall_request("What did I ask initially?") == "first"


def test_classifies_previous_query_requests():
    assert classify_query_recall_request("what was my previous query") == "previous"
    assert classify_query_recall_request("Repeat my last question") == "previous"
    assert classify_query_recall_request("What did I ask before?") == "previous"


def test_first_query_excludes_the_current_recall_request():
    history = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
        {"role": "user", "content": "what was my first query"},
    ]

    recalled = get_recalled_user_query(
        history,
        current_query="what was my first query?",
        mode="first",
    )

    assert recalled == "Explain monetary policy."


def test_previous_query_returns_immediately_previous_user_query():
    history = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
        {"role": "user", "content": "Compare repo rate and reverse repo rate."},
        {"role": "assistant", "content": "The repo rate ..."},
        {"role": "user", "content": "what was my previous query"},
    ]

    recalled = get_recalled_user_query(
        history,
        current_query="what was my previous query",
        mode="previous",
    )

    assert recalled == "Compare repo rate and reverse repo rate."


def test_current_message_is_removed_with_formatting_differences():
    history = [
        {"role": "user", "content": "What is GDP?"},
        {"role": "assistant", "content": "GDP means ..."},
        {"role": "user", "content": "<p>WHAT was my previous query?</p>"},
    ]

    recalled = get_recalled_user_query(
        history,
        current_query="what was my previous query",
        mode="previous",
    )

    assert recalled == "What is GDP?"


def test_recall_with_only_current_turn_returns_none():
    history = [{"role": "user", "content": "what was my first query"}]
    assert get_recalled_user_query(
        history,
        current_query="what was my first query",
        mode="first",
    ) is None


def test_merge_keeps_persisted_history_when_browser_sends_only_current_turn():
    persisted = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
    ]
    supplied = [
        {"role": "user", "content": "what was my previous query"},
    ]

    merged = merge_conversation_history(
        persisted,
        supplied,
        current_query="what was my previous query",
    )

    assert [turn["content"] for turn in merged] == [
        "Explain monetary policy.",
        "Monetary policy is ...",
        "what was my previous query",
    ]


def test_merge_does_not_duplicate_turns_already_persisted():
    persisted = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
    ]
    supplied = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
        {"role": "user", "content": "What is repo rate?"},
    ]

    merged = merge_conversation_history(
        persisted,
        supplied,
        current_query="What is repo rate?",
    )

    assert [turn["role"] for turn in merged] == ["user", "assistant", "user"]
    assert merged[-1]["content"] == "What is repo rate?"


def test_merge_preserves_repeated_identical_user_questions():
    persisted = [{"role": "user", "content": "What is GDP?"}]
    supplied = [
        {"role": "user", "content": "What is GDP?"},
        {"role": "user", "content": "What is GDP?"},
    ]

    merged = merge_conversation_history(
        persisted,
        supplied,
        current_query="What is GDP?",
    )

    assert len([turn for turn in merged if turn["role"] == "user"]) == 2


def test_merge_appends_current_query_even_when_it_repeats_a_persisted_query():
    persisted = [
        {"role": "user", "content": "What is GDP?"},
        {"role": "assistant", "content": "GDP means ..."},
    ]
    supplied = [{"role": "user", "content": "What is GDP?"}]

    merged = merge_conversation_history(
        persisted,
        supplied,
        current_query="What is GDP?",
    )

    assert [turn["role"] for turn in merged] == ["user", "assistant", "user"]
    assert merged[-1]["content"] == "What is GDP?"


def test_full_browser_transcript_restores_history_after_server_restart():
    supplied = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
        {"role": "user", "content": "Compare repo rate and reverse repo rate."},
        {"role": "assistant", "content": "The repo rate ..."},
    ]

    merged = merge_conversation_history(
        persisted_history=[],
        supplied_history=supplied,
        current_query="what was my first query",
    )

    assert get_recalled_user_query(
        merged,
        current_query="what was my first query",
        mode="first",
    ) == "Explain monetary policy."


def test_full_browser_transcript_wins_over_partial_server_history():
    persisted = [
        {"role": "user", "content": "Compare repo rate and reverse repo rate."},
        {"role": "assistant", "content": "The repo rate ..."},
    ]
    supplied = [
        {"role": "user", "content": "Explain monetary policy."},
        {"role": "assistant", "content": "Monetary policy is ..."},
        {"role": "user", "content": "Compare repo rate and reverse repo rate."},
        {"role": "assistant", "content": "The repo rate ..."},
    ]

    merged = merge_conversation_history(
        persisted_history=persisted,
        supplied_history=supplied,
        current_query="what was my first query",
    )

    assert get_recalled_user_query(
        merged,
        current_query="what was my first query",
        mode="first",
    ) == "Explain monetary policy."


def test_normalizer_ignores_html_case_and_punctuation():
    assert normalize_turn_content("<p>What was my previous query?</p>") == (
        normalize_turn_content("WHAT WAS MY PREVIOUS QUERY")
    )
