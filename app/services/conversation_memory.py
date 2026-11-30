"""
Deterministic conversation-memory helpers.

These helpers answer questions about the current chat from user turns only.
They do not use an LLM, semantic cache, or research workflow.
"""

import html
import re
from typing import Any, Dict, List, Optional


_TAG_PATTERN = re.compile(r"<[^>]+>")
_SPACE_PATTERN = re.compile(r"\s+")

_FIRST_QUERY_PATTERNS = (
    re.compile(r"\b(?:first|initial|earliest)\s+(?:user\s+)?(?:query|question|prompt|message)\b", re.I),
    re.compile(r"\bwhat\s+did\s+i\s+ask\s+(?:first|initially)\b", re.I),
    re.compile(r"\bwhat\s+was\s+the\s+first\s+(?:thing|question|query)\s+i\s+asked\b", re.I),
)

_PREVIOUS_QUERY_PATTERNS = (
    re.compile(r"\b(?:previous|last|earlier)\s+(?:user\s+)?(?:query|question|prompt)\b", re.I),
    re.compile(r"\bwhat\s+did\s+i\s+ask\s+(?:before|previously|last)\b", re.I),
    re.compile(r"\b(?:repeat|show|tell\s+me)\s+my\s+(?:previous|last)\s+(?:query|question)\b", re.I),
)


def normalize_turn_content(value: Any) -> str:
    """Normalize HTML-rendered chat text for safe equality comparisons."""
    text = html.unescape(str(value or ""))
    text = _TAG_PATTERN.sub(" ", text)
    text = text.replace("\u200b", "").replace("\ufeff", "")
    text = _SPACE_PATTERN.sub(" ", text).strip().casefold()
    # Ignore punctuation/formatting differences, but preserve word order.
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def classify_query_recall_request(query: str) -> Optional[str]:
    """Return 'first' or 'previous' when a query asks for chat recall."""
    text = str(query or "").strip()
    if any(pattern.search(text) for pattern in _FIRST_QUERY_PATTERNS):
        return "first"
    if any(pattern.search(text) for pattern in _PREVIOUS_QUERY_PATTERNS):
        return "previous"
    return None


def get_recalled_user_query(
    history: Optional[List[Dict[str, Any]]],
    current_query: str,
    mode: str,
) -> Optional[str]:
    """
    Return the first or immediately previous user question.

    The current request is removed once from the end-most matching user turn.
    Older repetitions of the same question are retained.
    """
    user_turns = []
    for turn in history or []:
        if not isinstance(turn, dict):
            continue
        role = str(turn.get("role", "user")).strip().lower()
        content = str(turn.get("content", "")).strip()
        if role == "user" and content:
            user_turns.append(content)

    current_normalized = normalize_turn_content(current_query)
    if current_normalized:
        for index in range(len(user_turns) - 1, -1, -1):
            if normalize_turn_content(user_turns[index]) == current_normalized:
                user_turns.pop(index)
                break

    if not user_turns:
        return None
    if mode == "first":
        return user_turns[0]
    if mode == "previous":
        return user_turns[-1]
    raise ValueError("mode must be 'first' or 'previous'")


def merge_conversation_history(
    persisted_history: Optional[List[Dict[str, Any]]],
    supplied_history: Optional[List[Dict[str, Any]]],
    current_query: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    Merge server-persisted turns with browser-supplied turns.

    Server history is authoritative for completed turns. Browser history is
    used as a fallback after reloads and contributes user turns that have not
    reached the server yet. This prevents a payload containing only the current
    message from masking earlier questions already stored on the server.
    """
    persisted = _clean_history(persisted_history)
    supplied = _clean_history(supplied_history)

    # Separate the current request from the browser payload. The current text
    # is appended exactly once at the end, even when the user repeats a query
    # that already exists in the conversation.
    normalized_current = normalize_turn_content(current_query)
    if normalized_current:
        for index in range(len(supplied) - 1, -1, -1):
            turn = supplied[index]
            if (
                turn["role"] == "user"
                and normalize_turn_content(turn["content"]) == normalized_current
            ):
                supplied.pop(index)
                break

    persisted_user_count = sum(1 for turn in persisted if turn["role"] == "user")
    supplied_user_count = sum(1 for turn in supplied if turn["role"] == "user")

    # Prefer the source with broader user-turn coverage. A short browser payload
    # must not hide older server history; a full browser transcript can restore
    # history after a server/container restart.
    if supplied and supplied_user_count >= persisted_user_count:
        merged = supplied
    else:
        merged = persisted

    if current_query and str(current_query).strip():
        merged = list(merged)
        merged.append({"role": "user", "content": str(current_query).strip()})
    return merged


def _clean_history(history: Optional[List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    cleaned: List[Dict[str, str]] = []
    for turn in history or []:
        if not isinstance(turn, dict):
            continue
        role = str(turn.get("role", "user")).strip().lower()
        content = str(turn.get("content", "")).strip()
        if role in {"user", "assistant"} and content:
            cleaned.append({"role": role, "content": content})
    return cleaned
