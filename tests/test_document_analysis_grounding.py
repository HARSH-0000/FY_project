import unittest
from unittest.mock import AsyncMock, patch

from app.agents.document_analysis import (
    DocumentAnalysisAgent,
    GROUNDED_SYSTEM_PROMPT,
)


class TestDocumentAnalysisGrounding(unittest.IsolatedAsyncioTestCase):
    async def test_missing_retrieval_context_does_not_trigger_general_answer(self):
        agent = DocumentAnalysisAgent()

        with patch(
            "app.agents.document_analysis.llm_service.invoke",
            new_callable=AsyncMock,
        ) as invoke:
            result = await agent.analyze(
                query="What was revenue in Q2?",
                documents=None,
                retrieved_context="",
                source_pages=[],
                conversation_history=[
                    {"role": "user", "content": "Summarize the uploaded report."},
                    {"role": "assistant", "content": "The report covers quarterly performance."},
                ],
            )

        self.assertIn("couldn't find relevant evidence", result["answer"])
        self.assertEqual(result["source_pages"], [])
        self.assertFalse(result["is_general_query"])
        invoke.assert_not_awaited()

    def test_document_prompt_forbids_unsupported_financial_conversions(self):
        self.assertIn("Never introduce an illustrative FX rate", GROUNDED_SYSTEM_PROMPT)
        self.assertIn("Never combine unrelated companies", GROUNDED_SYSTEM_PROMPT)
        self.assertIn("Do not emit JSON objects", GROUNDED_SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main()
