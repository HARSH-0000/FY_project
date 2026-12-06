"""Fast unit tests for IRIUM's task-based LLM model/provider policy."""

import unittest
from unittest.mock import patch

from app.core import settings
from app.core.model_config import ModelConfig, TaskType


class ModelRoutingPolicyTests(unittest.TestCase):
    def test_simple_query_uses_groq_20b(self):
        with patch.object(settings, "LLM_PROVIDER", "groq"):
            self.assertEqual(
                ModelConfig.get_provider_for_task(TaskType.SIMPLE_QUERY),
                "groq",
            )
            self.assertEqual(
                ModelConfig.get_model_for_task(TaskType.SIMPLE_QUERY),
                settings.GROQ_MODEL_STANDARD,
            )
            self.assertEqual(settings.GROQ_MODEL_STANDARD, "openai/gpt-oss-20b")

    def test_non_standard_groq_tasks_use_120b(self):
        task_types = (
            TaskType.QA_STANDARD,\n            TaskType.ROUTING,
            TaskType.LIGHTWEIGHT,
            TaskType.SUMMARIZATION,
            TaskType.SYNTHESIS_COMPLEX,
            TaskType.VERIFICATION,
        )
        with patch.object(settings, "LLM_PROVIDER", "groq"):
            for task_type in task_types:
                with self.subTest(task_type=task_type.value):
                    self.assertEqual(
                        ModelConfig.get_provider_for_task(task_type),
                        "groq",
                    )
                    self.assertEqual(
                        ModelConfig.get_model_for_task(task_type),
                        settings.GROQ_MODEL_COMPLEX,
                    )
                    self.assertEqual(
                        settings.GROQ_MODEL_COMPLEX,
                        "openai/gpt-oss-120b",
                    )

    def test_document_reasoning_uses_gemini_even_when_groq_is_primary(self):
        with (
            patch.object(settings, "LLM_PROVIDER", "groq"),
            patch.object(settings, "DOCUMENT_LLM_MODEL", "gemini-document-model"),
        ):
            self.assertEqual(
                ModelConfig.get_provider_for_task(TaskType.DOCUMENT_REASONING),
                "google",
            )
            self.assertEqual(
                ModelConfig.get_model_for_task(TaskType.DOCUMENT_REASONING),
                "gemini-document-model",
            )

    def test_document_fallback_never_switches_to_groq(self):
        with (
            patch.object(settings, "LLM_PROVIDER", "groq"),
            patch.object(settings, "GOOGLE_API_KEY", "test-google-key"),
            patch.object(settings, "DOCUMENT_LLM_FALLBACK_MODEL", "gemini-fallback-model"),
        ):
            fallback_chain = ModelConfig.get_fallback_chain(
                "gemini-document-model",
                primary_provider="google",
                task_type=TaskType.DOCUMENT_REASONING,
            )

        self.assertEqual(fallback_chain, [("google", "gemini-fallback-model")])
        self.assertTrue(all(provider == "google" for provider, _ in fallback_chain))


if __name__ == "__main__":
    unittest.main()
