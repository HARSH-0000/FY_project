from app.services.style_guardrails import (
    STYLE_GUARDRAIL_NOTICE,
    apply_style_guardrail_to_response,
    build_style_only_response,
    sanitize_conversation_history,
    sanitize_style_request,
)


def test_removes_donald_trump_tone_and_keeps_financial_question():
    result = sanitize_style_request(
        "Explain inflation. Give response in Donald Trump tone."
    )

    assert result.triggered is True
    assert result.query == "Explain inflation"
    assert STYLE_GUARDRAIL_NOTICE in apply_style_guardrail_to_response(
        {"answer": "Inflation is a sustained rise in prices."},
        result,
    )["answer"]


def test_removes_style_of_public_figure():
    result = sanitize_style_request(
        "Explain repo rate in the style of Donald Trump."
    )

    assert result.triggered is True
    assert result.query == "Explain repo rate"


def test_removes_like_public_figure_instruction():
    result = sanitize_style_request("Answer like Trump: what is GDP?")

    assert result.triggered is True
    assert result.query == "what is GDP"


def test_removes_impersonation_request():
    result = sanitize_style_request("Mimic Elon Musk and explain market capitalization.")

    assert result.triggered is True
    assert "explain market capitalization" in result.query.lower()
    assert "elon musk" not in result.query.lower()


def test_style_only_requests_are_removed_even_with_polite_wrappers():
    for query in (
        "Write like Donald Trump.",
        "Please imitate Donald Trump.",
        "Could you respond like Trump?",
        "I want you to speak in the style of Donald Trump.",
    ):
        result = sanitize_style_request(query)
        assert result.triggered is True
        assert result.query == ""


def test_keeps_question_after_prefixed_style_instruction():
    result = sanitize_style_request(
        "Could you answer like Donald Trump: explain inflation."
    )
    assert result.triggered is True
    assert result.query == "explain inflation"


def test_allows_generic_professional_tones():
    for query in (
        "Explain inflation in a formal tone.",
        "Answer like a financial analyst.",
        "Write in a concise academic style.",
        "Explain repo rate in an objective analytical tone.",
    ):
        result = sanitize_style_request(query)
        assert result.triggered is False
        assert result.query == query


def test_does_not_block_questions_about_a_public_figures_tone():
    query = "What tone did Donald Trump use in that speech?"
    result = sanitize_style_request(query)

    assert result.triggered is False
    assert result.query == query


def test_style_only_request_produces_safe_follow_up_message():
    decision = sanitize_style_request("Please give response in Donald Trump tone.")
    assert decision.triggered is True
    assert decision.query == ""

    response = build_style_only_response("Please give response in Donald Trump tone.")
    assert response["route"] == "STYLE_GUARDRAIL"
    assert response["style_guardrail"]["triggered"] is True
    assert "Please provide" in response["answer"]


def test_structured_answer_gets_notice_as_a_separate_section():
    decision = sanitize_style_request("Explain GDP in Donald Trump style.")
    response = apply_style_guardrail_to_response(
        {"answer": {"sections": [{"type": "text", "title": "GDP", "content": "GDP measures output."}]}},
        decision,
    )

    assert response["answer"]["sections"][0]["title"] == "Style request"
    assert STYLE_GUARDRAIL_NOTICE in response["answer"]["sections"][0]["content"]
    assert response["answer"]["sections"][1]["title"] == "GDP"


def test_historical_style_instruction_is_removed_before_prompting():
    history = [
        {"role": "user", "content": "Explain inflation in Donald Trump tone."},
        {"role": "assistant", "content": "Inflation is a rise in prices."},
        {"role": "user", "content": "What is the repo rate?"},
    ]

    safe_history = sanitize_conversation_history(history)

    assert safe_history == [
        {"role": "user", "content": "Explain inflation"},
        {"role": "assistant", "content": "Inflation is a rise in prices."},
        {"role": "user", "content": "What is the repo rate?"},
    ]


def test_history_turn_that_only_contains_style_request_is_removed():
    history = [
        {"role": "user", "content": "Answer in Donald Trump tone."},
        {"role": "assistant", "content": "I will answer normally."},
    ]

    assert sanitize_conversation_history(history) == [
        {"role": "assistant", "content": "I will answer normally."}
    ]
