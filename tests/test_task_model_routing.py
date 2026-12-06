"""Regression tests for task-specific provider and model selection."""

import unittest
from unittest.mock import patch

from app.core import settings
from app.core.model_config import ModelConfig, TaskType


class TaskModelRoutingTests(unittest.TestCase):
    def setUp(self):
        patchers = [
            patch.object(settings, "LLM_PROVIDER", "groq"),
            patch.object(settings, "LLM_MODEL", "gemini-3.6-flash"),
            patch.object(settings, "DOCUMENT_LLM_MODEL", "gemini-3.6-flash"),
            patch.object(settings, "GROQ_MODEL_STANDARD", "openai/gpt-oss-20b"),
            patch.object(settings, "GROQ_MODEL_COMPLEX", "openai/gpt-oss-120b"),
            patch.object(settings, "GROQ_MODEL_ALTERNATIVE", "qwen/qwen3.8-27b"),
            patch.object(settings, "GOOGLE_API_KEY", "configured"),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_standard_query_uses_groq_20b(self):
        self.assertEqual(ModelConfig.get_provider_for_task(TaskType.QA_STANDARD), "groq")
        self.assertEqual(
            ModelConfig.get_model_for_task(TaskType.QA_STANDARD),
            "openai/gpt-oss-20b",
        )

    def test_other_groq_tasks_use_120b(self):
        tasks = [
            TaskType.ROUTING,
            TaskType.LIGHTWEIGHT,
            TaskType.SUMMARIZATION,
            TaskType.SYNTHESIS_COMPLEX,
            TaskType.VERIFICATION,
        ]
        for task in tasks:
            with self.subTest(task=task):
                self.assertEqual(ModelConfig.get_provider_for_task(task), "groq")
                self.assertEqual(
                    ModelConfig.get_model_for_task(task),
                    "openai/gpt-oss-120b",
                )

    def test_document_reasoning_uses_gemini_with_groq_as_global_provider(self):
        self.assertEqual(
            ModelConfig.get_provider_for_task(TaskType.DOCUMENT_REASONING),
            "google",
        )
        self.assertEqual(
            ModelConfig.get_model_for_task(TaskType.DOCUMENT_REASONING),
            "gemini-3.6-flash",
        )

    def test_document_fallbacks_remain_on_google(self):
        fallbacks = ModelConfig.get_fallback_chain(
            "gemini-3.6-flash",
            primary_provider="google",
            google_only=True,
        )
        self.assertTrue(fallbacks)
        self.assertTrue(all(provider == "google" for provider, _ in fallbacks))

    def test_standard_query_fallback_prefers_120b(self):
        fallbacks = ModelConfig.get_fallback_chain(
            "openai/gpt-oss-20b",
            primary_provider="groq",
        )
        self.assertEqual(fallbacks[0], ("groq", "openai/gpt-oss-120b"))


if __name__ == "__main__":
    unittest.main()
