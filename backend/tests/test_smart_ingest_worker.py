"""Worker lifecycle tests with external services replaced by mocks."""

import unittest
from contextlib import ExitStack
from unittest.mock import patch

from app.workers import smart_ingest_worker as worker


class SmartIngestWorkerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        names = (
            "get_processing_job", "get_uploaded_file_from_db", "write_uploaded_file_to_temp",
            "update_processing_job", "extract_text_from_pdf", "split_text_into_chunks",
            "save_chunks_to_json", "enrich_all_chunks_file", "index_enriched_chunks_in_pgvector",
            "generate_document_summary", "find_theme_by_id", "register_document",
            "delete_uploaded_file_from_db", "create_usage_log", "remove_file_if_exists",
        )
        self.mocks = {name: self.stack.enter_context(patch.object(worker, name)) for name in names}
        self.mocks["get_processing_job"].return_value = {"payload": {
            "admin_user_id": "admin-1", "admin_email": "admin@example.test",
            "ip_address": "test-ip", "uploaded_file_id": "upload-1",
            "original_filename": "manual.pdf",
        }}
        self.mocks["get_uploaded_file_from_db"].return_value = {
            "uploaded_file_id": "upload-1", "original_filename": "manual.pdf",
            "stored_filename": "stored.pdf", "file_path": "db://uploaded_files/upload-1",
        }
        self.mocks["write_uploaded_file_to_temp"].return_value = "temp.pdf"
        self.mocks["extract_text_from_pdf"].return_value = {
            "pages": ["page"], "file_path": "temp.pdf", "total_pages": 1, "total_chars": 4,
        }
        self.mocks["split_text_into_chunks"].return_value = ["chunk"]
        self.mocks["save_chunks_to_json"].return_value = {
            "chunks_file": "chunks.json", "total_chunks": 1,
        }
        self.mocks["enrich_all_chunks_file"].return_value = {
            "enriched_chunks_file": "enriched.json", "total_enriched_chunks": 1,
        }
        self.mocks["index_enriched_chunks_in_pgvector"].return_value = {
            "document_id": "doc-1", "collection_name": "collection-1",
            "total_enriched_chunks": 1, "total_embeddings": 1,
        }
        self.mocks["generate_document_summary"].return_value = {"summary": {
            "document_summary": "summary", "document_type": "manual",
        }}
        self.mocks["find_theme_by_id"].return_value = {
            "theme_id": "generic_pdf", "name": "Generic",
        }
        self.mocks["register_document"].return_value = {"document_id": "doc-1"}
        self.mocks["delete_uploaded_file_from_db"].return_value = True

    def run_job(self):
        worker.run_smart_ingest_job(
            "job-1", {"uploaded_file_id": "upload-1"}, "generic_pdf", 1000, 200, 10,
        )

    def test_success_preserves_progress_registration_and_cleanup(self):
        enriched = self.mocks["enrich_all_chunks_file"].return_value

        def enrich_with_progress(**kwargs):
            kwargs["progress_callback"](1, 2)
            return enriched

        self.mocks["enrich_all_chunks_file"].side_effect = enrich_with_progress
        self.run_job()

        updates = [call.args[1] for call in self.mocks["update_processing_job"].call_args_list]
        self.assertEqual([update["progress"] for update in updates], [5, 15, 30, 55, 80, 90, 100])
        self.assertEqual(updates[-1]["status"], worker.STATUS_COMPLETED)
        self.assertTrue(updates[-1]["result"]["uploaded_file_deleted"])
        payload = self.mocks["register_document"].call_args.args[0]
        self.assertEqual(payload["document_id"], "doc-1")
        self.assertEqual(payload["document_summary"], "summary")
        self.mocks["delete_uploaded_file_from_db"].assert_called_once_with("upload-1")
        self.mocks["remove_file_if_exists"].assert_called_once_with("temp.pdf")
        self.assertEqual(self.mocks["create_usage_log"].call_args.kwargs["event_type"],
                         worker.EVENT_SMART_INGEST_COMPLETED)

    def test_processing_failure_marks_job_and_removes_temporary_upload(self):
        self.mocks["extract_text_from_pdf"].side_effect = ValueError("invalid PDF")
        with patch.object(worker.logger, "exception") as logged_error:
            self.run_job()

        updates = [call.args[1] for call in self.mocks["update_processing_job"].call_args_list]
        self.assertEqual(updates[-1]["status"], worker.STATUS_FAILED)
        self.assertEqual(updates[-1]["error"], "invalid PDF")
        logged_error.assert_called_once()
        self.mocks["register_document"].assert_not_called()
        self.mocks["delete_uploaded_file_from_db"].assert_called_once_with("upload-1")
        self.mocks["remove_file_if_exists"].assert_called_once_with("temp.pdf")
        self.assertEqual(self.mocks["create_usage_log"].call_args.kwargs["event_type"],
                         worker.EVENT_SMART_INGEST_FAILED)


if __name__ == "__main__":
    unittest.main()
