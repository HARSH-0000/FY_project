"""
Centralized model and provider assignment for the Irium multi-agent system.

Policy:
- Standard/simple user questions: Groq GPT-OSS 20B.
- All other Groq agent tasks: Groq GPT-OSS 120B.
- Uploaded-document reasoning: Google Gemini, independently of the primary
  Groq provider configured for research tasks.
- Provider fallbacks are task-aware; document reasoning stays on Gemini.
"""

from enum import Enum
from typing import Dict, Any, List, Tuple, Optional

from app.core import settings


class TaskType(str, Enum):
    ROUTING = "routing"
    LIGHTWEIGHT = "lightweight"
    SIMPLE_QUERY = "simple_query"\n    QA_STANDARD = "qa_standard"
    SUMMARIZATION = "summarization"
    SYNTHESIS_COMPLEX = "synthesis_complex"
    DOCUMENT_REASONING = "document_reasoning"
    VERIFICATION = "verification"


class ModelConfig:
    """Centralized policy and parameters for LLM task assignment."""

    @staticmethod
    def get_provider_for_task(task_type: Optional[TaskType]) -> str:
        """Select Gemini for document reasoning and the configured provider otherwise."""
        if task_type == TaskType.DOCUMENT_REASONING:
            return "google"
        return settings.LLM_PROVIDER

    @staticmethod
    def get_model_for_task(task_type: TaskType) -> str:
        """Return the preferred model for the task's selected provider."""
        if task_type == TaskType.DOCUMENT_REASONING:
            return settings.DOCUMENT_LLM_MODEL

        if settings.LLM_PROVIDER == "google":
            return settings.LLM_MODEL or "gemini-3.6-flash"

        # Only the simple-query agent uses the smaller model. Routing,
        # planning, verification, summarization and synthesis use the larger one.
        if task_type == TaskType.SIMPLE_QUERY:
            return settings.GROQ_MODEL_STANDARD

        return settings.GROQ_MODEL_COMPLEX

    @staticmethod
    def get_task_parameters(task_type: TaskType) -> Dict[str, Any]:
        """Return temperature and token limits tailored to task type."""
        configs = {
            TaskType.ROUTING: {"temperature": 0.0, "max_tokens": 150},
            TaskType.LIGHTWEIGHT: {"temperature": 0.1, "max_tokens": 1024},
            TaskType.SIMPLE_QUERY: {"temperature": 0.2, "max_tokens": 2048},\n            TaskType.QA_STANDARD: {"temperature": 0.2, "max_tokens": 2048},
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
        task_type: Optional[TaskType] = None,
    ) -> List[Tuple[str, str]]:
        """
        Return ordered (provider, model) fallbacks.

        Document reasoning is deliberately restricted to Gemini fallbacks so a
        document request is never silently sent to a Groq model.
        """
        primary_provider = primary_provider or settings.LLM_PROVIDER

        if task_type == TaskType.DOCUMENT_REASONING:
            fallback = settings.DOCUMENT_LLM_FALLBACK_MODEL
            if settings.GOOGLE_API_KEY and fallback and fallback != preferred_model:
                return [("google", fallback)]
            return []

        if primary_provider == "google":
            return [
                ("groq", settings.GROQ_MODEL_COMPLEX),
                ("groq", settings.GROQ_MODEL_STANDARD),
                ("groq", settings.GROQ_MODEL_ALTERNATIVE),
                ("google", "gemini-3.8-flash"),
                ("google", "gemini-flash-latest"),
            ]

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
                ("google", settings.DOCUMENT_LLM_MODEL),
                ("google", settings.DOCUMENT_LLM_FALLBACK_MODEL),
            ])

        unique_chain = []
        seen = {(primary_provider, preferred_model)}
        for item in chain:
            if item not in seen:
                unique_chain.append(item)
                seen.add(item)
        return unique_chain
