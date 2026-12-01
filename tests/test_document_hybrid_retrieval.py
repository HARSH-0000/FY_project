"""Regression tests for document-scoped hybrid retrieval."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from app.services.document_store import DocumentStore


class HybridDocumentRetrievalTests(unittest.TestCase):
    def setUp(self):
        handle = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        handle.close()
        self.db_path = Path(handle.name)
        self.store = DocumentStore(self.db_path)
        self.store.save_document(
            document_id="doc_test",
            filename="report.pdf",
            file_type="pdf",
            page_count=2,
            size_bytes=100,
            full_text="Net revenue and operating income.",
            metadata={},
            session_id="session_a",
        )

    def tearDown(self):
        self.db_path.unlink(missing_ok=True)

    def test_dense_and_bm25_results_are_fused(self):
        self.store.save_chunks(
            document_id="doc_test",
            session_id="session_a",
            filename="report.pdf",
            chunks=[
                {
                    "chunk_id": "chunk_revenue",
                    "page_number": 1,
                    "chunk_index": 0,
                    "content": "Net revenue was INR 450 crore in FY2026.",
                    "metadata": {},
                    "embedding": np.array([1.0, 0.0], dtype=np.float32).tobytes(),
                },
                {
                    "chunk_id": "chunk_costs",
                    "page_number": 2,
                    "chunk_index": 0,
                    "content": "Operating expenses increased during the year.",
                    "metadata": {},
                    "embedding": np.array([0.0, 1.0], dtype=np.float32).tobytes(),
                },
            ],
        )
        results = self.store.search_chunks(
            query="net revenue",
            session_id="session_a",
            top_k=2,
            query_embedding=np.array([1.0, 0.0], dtype=np.float32).tobytes(),
        )
        self.assertEqual(results[0]["chunk_id"], "chunk_revenue")
        self.assertIn("bm25", results[0]["retrieval_method"])
        self.assertIn("dense", results[0]["retrieval_method"])

    def test_session_filter_prevents_cross_session_retrieval(self):
        self.store.save_chunks(
            document_id="doc_test",
            session_id="session_a",
            filename="report.pdf",
            chunks=[{
                "chunk_id": "private_chunk",
                "page_number": 1,
                "chunk_index": 0,
                "content": "Confidential revenue detail.",
                "metadata": {},
                "embedding": None,
            }],
        )
        results = self.store.search_chunks(
            query="revenue",
            session_id="another_session",
            top_k=5,
        )
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
