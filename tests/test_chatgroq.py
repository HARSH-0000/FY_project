"""Opt-in smoke test for the configured Groq API.

This test is intentionally excluded from normal unit-test runs because it
requires a live API key, network access, and may incur provider usage.
Run explicitly with RUN_GROQ_INTEGRATION=1.
"""
import os
import unittest
from pathlib import Path


class TestGroqIntegration(unittest.TestCase):
    @unittest.skipUnless(
        os.getenv("RUN_GROQ_INTEGRATION") == "1",
        "Set RUN_GROQ_INTEGRATION=1 to run the live Groq API smoke test.",
    )
    def test_groq_api_smoke(self):
        # Load the project .env only when the opt-in integration test runs.
        try:
            from dotenv import load_dotenv
        except ImportError:
            self.fail("python-dotenv is required for the Groq integration test.")

        env_path = Path(__file__).resolve().parents[1] / ".env"
        load_dotenv(env_path)

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            self.fail("GROQ_API_KEY is required when RUN_GROQ_INTEGRATION=1.")

        try:
            from langchain_groq import ChatGroq
        except ImportError:
            self.fail("langchain-groq is required for the Groq integration test.")

        # Keep the smoke test aligned with the project's currently configured
        # Groq model, while allowing an explicit override for provider testing.
        from app.core.config import settings

        model = os.getenv("GROQ_TEST_MODEL") or settings.GROQ_MODEL_STANDARD
        llm = ChatGroq(model=model, api_key=api_key, temperature=0)
        response = llm.invoke("Say hello in one short sentence.")

        self.assertTrue(response.content.strip())


if __name__ == "__main__":
    unittest.main()
