"""
Task-based LLM provider and model routing for IRIUM.

When Groq is the primary provider:
- Standard/simple user questions: Groq openai/gpt-oss-20b
- Other research, routing, verification, planning and synthesis tasks: Groq openai/gpt-oss-120b
- Uploaded-document reasoning: Google Gemini (DOCUMENT_LLM_MODEL)
- Document reasoning stays on Google Gemini fallbacks; it does not silently switch to Groq.
"""

from enum import Enum
from typing import Dict, Any, List, Tuple, Optional

from app.core import settings


class TaskType(str, Enum):
    ROUTING = "routing"
    LIGHTWEIGHT = "lightweight"
    QA_STANDARD = "qa_standard"
    SUMMARIZATION = "summarization"
    SYNTHESIS_COMPLEX = "synthesis_complex"
    DOCUMENT_REASONING = "document_reasoning"
    VERIFICATION = "verification"


class ModelConfig:
    """Centralized policy for task-specific LLM provider and model assignment."""

    @staticmethod
    def get_provider_for_task(task_type: TaskType) -> str:
        """Select Gemini exclusively for document reasoning; use configured provider otherwise."""
        if task_type == TaskType.DOCUMENT_REASONING:
            return "google"
        return settings.LLM_PROVIDER

    @staticmethod
    def get_model_for_task(
        task_type: TaskType,
        provider: Optional[str] = None,
    ) -> str:
        """Return the model assigned to a task on the selected provider."""
        provider_to_use = provider or ModelConfig.get_provider_for_task(task_type)

        if provider_to_use == "google":
            if task_type == TaskType.DOCUMENT_REASONING:
                return settings.DOCUMENT_LLM_MODEL
            return settings.LLM_MODEL or "gemini-3.6-flash"

        if provider_to_use == "groq":
            # Only the standard/simple QA agent uses the 20B model.
            if task_type == TaskType.QA_STANDARD:
                return settings.GROQ_MODEL_STANDARD

            # All other Groq tasks use the 120B model.
            return settings.GROQ_MODEL_COMPLEX

        raise ValueError(f"Unsupported LLM provider for task: {provider_to_use}")

    @staticmethod
    def get_task_parameters(task_type: TaskType) -> Dict[str, Any]:
        """Return temperature and token limits tailored to task type."""
        configs = {
            TaskType.ROUTING: {"temperature": 0.0, "max_tokens": 150},
            TaskType.LIGHTWEIGHT: {"temperature": 0.1, "max_tokens": 1024},
            TaskType.QA_STANDARD: {"temperature": 0.2, "max_tokens": 2048},
            TaskType.SUMMARIZATION: {"temperature": 0.1, "max_tokens": 4096},
            TaskType.SYNTHESIS_COMPLEX: {"temperature": 0.2, "max_tokens": 6144},
            TaskType.DOCUMENT_REASONING: {"temperature": 0.1, "max_tokens": 4096},
            TaskType.VERIFICATION: {"temperature": 0.0, "max_tokens": 2048},
        }
        return configs.get(task_type, {"temperature": 0.2, "max_tokens": 2048})

    @staticmethod
    def get_fallback_chain(
        preferred_model: str,
        primary_provider: Optional[str] = None,
        google_only: bool = False,
    ) -> List[Tuple[str, str]]:
        """
        Return ordered (provider, model) fallbacks.

        Document reasoning sets google_only=True so a document request remains
        on Gemini even when an alternate model is needed.
        """
        provider = primary_provider or settings.LLM_PROVIDER

        if google_only:
            return [
                ("google", "gemini-3.8-flash"),
                ("google", "gemini-flash-latest"),
            ]

        if provider == "google":
            return [
                ("groq", settings.GROQ_MODEL_STANDARD),
                ("groq", settings.GROQ_MODEL_ALTERNATIVE),
                ("google", "gemini-3.8-flash"),
                ("google", "gemini-flash-latest"),
            ]

        # Groq is the primary provider.
        if preferred_model == settings.GROQ_MODEL_COMPLEX:
            chain = [
                ("groq", settings.GROQ_MODEL_STANDARD),
                ("groq", settings.GROQ_MODEL_ALTERNATIVE),
            ]
        elif preferred_model == settings.GROQ_MODEL_STANDARD:
            chain = [
                ("groq", settings.GROQ_MODEL_COMPLEX),
                ("groq", settings.GROQ_MODEL_ALTERNATIVE),
            ]
        else:
            chain = [
                ("groq", settings.GROQ_MODEL_COMPLEX),
                ("groq", settings.GROQ_MODEL_STANDARD),
            ]

        if settings.GOOGLE_API_KEY:
            chain.extend([
                ("google", "gemini-3.6-flash"),
                ("google", "gemini-3.8-flash"),
            ])

        return chain
