"""
Integration & Unit Test Pipeline for ResearchMate RAG API.
Run with: python test_pipeline.py
"""

import os
import sys
import unittest
from fastapi.testclient import TestClient

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from main import app
from app.storage.document_storage import LocalDocumentStorage
from app.rag.splitter import chunk_pages


class TestResearchMatePipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_root_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "message": "ResearchMate API is running"})

    def test_02_list_documents(self):
        response = self.client.get("/documents")
        self.assertEqual(response.status_code, 200)
        self.assertIn("documents", response.json())

    def test_03_upload_non_pdf_fails(self):
        response = self.client.post("/upload", files={"file": ("test.txt", b"hello world", "text/plain")})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Only PDF files are supported", response.json()["detail"])

    def test_04_chunking(self):
        pages = [{"page_number": 1, "text": "Section 1: Background\n\nThis is a sample research text for testing chunking."}]
        chunks = chunk_pages(pages, source="sample.pdf", chunk_size=50, chunk_overlap=10)
        self.assertGreater(len(chunks), 0)
        self.assertEqual(chunks[0]["metadata"]["source"], "sample.pdf")
        self.assertEqual(chunks[0]["metadata"]["page"], 1)

    def test_05_storage_lifecycle(self):
        test_dir = "./data/test_documents_tmp"
        storage = LocalDocumentStorage(test_dir)
        try:
            doc_id = "test_doc_xyz"
            storage.save_document(doc_id, b"%PDF-1.4 dummy pdf data", "sample.pdf")
            self.assertIn(doc_id, storage.list_documents())
            data = storage.get_document(doc_id)
            self.assertEqual(data, b"%PDF-1.4 dummy pdf data")
            storage.delete_document(doc_id)
            self.assertNotIn(doc_id, storage.list_documents())
        finally:
            if os.path.exists(test_dir):
                import shutil
                shutil.rmtree(test_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
