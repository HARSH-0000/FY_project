"""Regression tests for document upload and session follow-up handling."""

import importlib
import unittest
from unittest.mock import AsyncMock, patch

from app.core import settings
from app.documents.parser import document_parser


class DocumentParserFallbackTests(unittest.TestCase):
    def test_pdf_upload_uses_lightweight_parser_when_docling_is_missing(self):
        expected = {"text_content": "PDF text", "pages": []}
        with (
            patch.object(settings, "DOCUMENT_PARSER_BACKEND", "docling"),
            patch("app.documents.parser.importlib.util.find_spec", return_value=None),
            patch("app.documents.parser.pdf_parser.parse", return_value=expected) as parse_pdf,
        ):
            result = document_parser.parse("report.pdf", "pdf")

        self.assertIs(result, expected)
        parse_pdf.assert_called_once_with("report.pdf")

    def test_docx_upload_uses_lightweight_parser_when_docling_is_missing(self):
        expected = {"text_content": "DOCX text", "metadata": {}}
        with (
            patch.object(settings, "DOCUMENT_PARSER_BACKEND", "docling"),
            patch("app.documents.parser.importlib.util.find_spec", return_value=None),
            patch("app.documents.parser.docx_parser.parse", return_value=expected) as parse_docx,
        ):
            result = document_parser.parse("policy.docx", "docx")

        self.assertIs(result, expected)
        parse_docx.assert_called_once_with("policy.docx")


class DocumentFollowUpAwaitTests(unittest.IsolatedAsyncioTestCase):
    async def test_follow_up_awaits_document_context_retrieval(self):
        route = importlib.import_module("app.api.routes.documents")
        documents = [{"document_id": "doc_test", "filename": "policy.pdf"}]

        with (
            patch.object(route.settings, "PII_DETECTION_ENABLED", False),
            patch.object(route.document_store, "get_session_documents", return_value=documents),
            patch.object(route.document_service, "retrieve_context", new_callable=AsyncMock) as retrieve,
            patch.object(route.document_analysis_agent, "analyze", new_callable=AsyncMock) as analyze,
            patch.object(
                route,
                "apply_style_guardrail_to_response",
                side_effect=lambda response, _decision: response,
            ),
        ):
            retrieve.return_value = {
                "context_text": "Travel expenses are reimbursable with receipts.",
                "source_pages": [2],
            }
            analyze.return_value = {
                "answer": "Eligible travel expenses require receipts. [Page 2]",
                "source_pages": [2],
                "is_general_query": False,
            }

            result = await route.analyze_documents(
                query="Which travel expenses are reimbursable?",
                files=None,
                session_id="chat_test",
                document_id=None,
                conversation_history=None,
            )

        retrieve.assert_awaited_once_with(
            query="Which travel expenses are reimbursable?",
            session_id="chat_test",
            document_id="doc_test",
            top_k=4,
        )
        analyze.assert_awaited_once()
        self.assertIn("Eligible travel expenses", result["answer"])
        self.assertEqual(result["documents"], ["policy.pdf"])


if __name__ == "__main__":
    unittest.main()
