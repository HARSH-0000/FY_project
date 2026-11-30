"""
Guardrails for requests to imitate living public figures.

The guardrail removes only the style-imitation instruction. Any remaining
question continues through the normal IRIUM research/document workflow.
"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


STYLE_GUARDRAIL_NOTICE = (
    "I can’t imitate a living public figure’s exact voice or distinctive style. "
    "I’ll answer in a clear, neutral, professional tone instead."
)

# Keep this list explicit and maintainable. Generic professional tones such as
# "formal", "analytical", "investor", or "academic" are not blocked.
_LIVING_PUBLIC_FIGURES = (
    "donald\\s+trump",
    "trump",
    "elon\\s+musk",
    "joe\\s+biden",
    "barack\\s+obama",
    "narendra\\s+modi",
    "kamala\\s+harris",
    "taylor\\s+swift",
    "beyonce",
    "oprah\\s+winfrey",
    "warren\\s+buffett",
    "bill\\s+gates",
    "mark\\s+zuckerberg",
    "jeff\\s+bezos",
    "cristiano\\s+ronaldo",
    "lionel\\s+messi",
    "greta\\s+thunberg",
)

_NAME = r"(?:" + "|".join(_LIVING_PUBLIC_FIGURES) + r")"
_STYLE = r"(?:tone|style|voice|speaking\s+style|writing\s+style|delivery)"

# Match clear imitation instructions, not ordinary questions about a public
# figure (for example, "What tone did Donald Trump use in that speech?").
_STYLE_REQUEST_PATTERNS = (
    re.compile(
        rf"\b(?:in|with)\s+(?:(?:the|a)\s+)?{_NAME}(?:['’]s)?\s+{_STYLE}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:in|with)\s+(?:(?:the|a)\s+)?{_STYLE}\s+of\s+{_NAME}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:like|as)\s+(?:the\s+)?{_NAME}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:imitate|mimic|impersonate|copy|emulate)\s+(?:the\s+)?{_NAME}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:answer|respond|reply|write|speak|talk|sound|use|adopt|give|provide)"
        rf"\b[^.!?\n]{{0,60}}\b{_NAME}(?:['’]s)?\s+{_STYLE}\b",
        re.IGNORECASE,
    ),
)


@dataclass(frozen=True)
class StyleGuardrailDecision:
    """Sanitized query plus whether a protected style request was removed."""

    query: str
    triggered: bool

    @property
    def notice(self) -> str:
        return STYLE_GUARDRAIL_NOTICE if self.triggered else ""


def _clean_query_shell(text: str) -> str:
    """Remove leftover request wrappers after the style clause is stripped."""
    text = text.strip(" \\t\\r\\n,;:.-!?")
    text = re.sub(
        r"^\s*(?:(?:please\s+)?(?:could|can|would)\s+you|"
        r"(?:please\s+)?i\s+(?:want|would\s+like)\s+you\s+to)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^\s*(?:please\s+)?(?:give|provide)\s+(?:me\s+)?(?:a\s+)?"
        r"(?:response|answer)\b[\s,:;.-]*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(?:please\s+)?(?:give|provide)\s+(?:me\s+)?(?:a\s+)?"
        r"(?:response|answer)\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"^\s*(?:please\s+)?(?:answer|respond|reply|write|speak|talk|say)"
        r"\s*(?:to\s+me)?\s*[:,;.-]+\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = text.strip(" \t\r\n,;:.-!?")
    text = re.sub(
        r"\b(?:please\s+)?(?:answer|respond|reply|write|speak|talk|say|sound|"
        r"imitate|mimic|impersonate|copy|emulate|use|adopt)\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"^\s*please\s*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(?:in|with|like|as)\s*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^\s*(?:and|then)\s+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^\s*(?:about|on|regarding|for)\s+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" \t\r\n,;:.-")


def sanitize_style_request(query: str) -> StyleGuardrailDecision:
    """
    Remove requests to imitate a listed living public figure.

    Examples:
      "Explain inflation in Donald Trump tone" -> "Explain inflation"
      "Answer like Trump: what is GDP?"        -> "what is GDP?"
      "Use a formal analytical tone"           -> unchanged
    """
    cleaned = str(query or "")
    triggered = False

    for pattern in _STYLE_REQUEST_PATTERNS:
        cleaned, replacements = pattern.subn(" ", cleaned)
        triggered = triggered or replacements > 0

    if triggered:
        cleaned = _clean_query_shell(cleaned)

    return StyleGuardrailDecision(query=cleaned, triggered=triggered)


def sanitize_conversation_history(
    history: Optional[List[Dict[str, Any]]],
) -> List[Dict[str, str]]:
    """
    Remove imitation instructions from historical user turns before they are
    placed in resolver or agent prompts. Assistant turns remain unchanged.
    """
    safe_history: List[Dict[str, str]] = []
    for turn in history or []:
        if not isinstance(turn, dict):
            continue

        role = str(turn.get("role", "user")).strip().lower()
        content = str(turn.get("content", "")).strip()
        if role not in {"user", "assistant"} or not content:
            continue

        if role == "user":
            decision = sanitize_style_request(content)
            content = decision.query
            # A turn containing only a style command contributes no topic.
            if not content:
                continue

        safe_history.append({"role": role, "content": content})

    return safe_history


def apply_style_guardrail_to_response(
    response: Dict[str, Any],
    decision: StyleGuardrailDecision,
) -> Dict[str, Any]:
    """Add a visible neutral-tone notice without changing the research result."""
    if not decision.triggered:
        return response

    answer = response.get("answer")
    if isinstance(answer, dict) and isinstance(answer.get("sections"), list):
        answer["sections"].insert(
            0,
            {
                "type": "text",
                "title": "Style request",
                "content": decision.notice,
            },
        )
    elif isinstance(answer, str):
        response["answer"] = (
            f"{decision.notice}\n\n{answer}" if answer.strip() else decision.notice
        )
    elif answer is None:
        response["answer"] = decision.notice
    else:
        response["answer"] = f"{decision.notice}\n\n{answer}"

    response["style_guardrail"] = {
        "triggered": True,
        "action": "style_instruction_removed",
        "response_tone": "neutral_professional",
    }
    return response


def build_style_only_response(original_query: str) -> Dict[str, Any]:
    """Safe response when the user supplied only an imitation request."""
    return {
        "answer": (
            f"{STYLE_GUARDRAIL_NOTICE}\n\n"
            "Please provide the finance, economics, or document question you "
            "would like IRIUM to answer."
        ),
        "original_query": original_query,
        "resolved_query": "",
        "evidence": [],
        "sources": [],
        "visualizations": [],
        "route": "STYLE_GUARDRAIL",
        "cached": False,
        "style_guardrail": {
            "triggered": True,
            "action": "style_instruction_removed",
            "response_tone": "neutral_professional",
        },
    }
