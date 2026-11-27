"""RQ failures must be visible even when the ingest function never starts."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services import queue_service


class QueueFailureTests(unittest.TestCase):
    def test_failure_before_worker_import_marks_job_and_cleans_upload(self):
        job = SimpleNamespace(args=("job-1",))
        processing_job = {
            "status": "pending",
            "payload": {"uploaded_file_id": "upload-1"},
        }
        with patch.object(queue_service, "get_processing_job", return_value=processing_job), patch.object(
            queue_service, "update_processing_job"
        ) as update_job, patch.object(queue_service, "delete_uploaded_file_from_db") as delete_file:
            queue_service.mark_smart_ingest_failed(job, None, ImportError, ImportError(), None)

        self.assertEqual(update_job.call_args.args[0], "job-1")
        self.assertEqual(update_job.call_args.args[1]["status"], "failed")
        self.assertNotIn("ImportError", update_job.call_args.args[1]["error"])
        delete_file.assert_called_once_with("upload-1")

    def test_failure_callback_does_not_overwrite_terminal_status(self):
        job = SimpleNamespace(args=("job-1",))
        with patch.object(queue_service, "get_processing_job", return_value={"status": "failed"}), patch.object(
            queue_service, "update_processing_job"
        ) as update_job, patch.object(queue_service, "delete_uploaded_file_from_db") as delete_file:
            queue_service.mark_smart_ingest_failed(job, None, RuntimeError, RuntimeError(), None)

        update_job.assert_not_called()
        delete_file.assert_not_called()


if __name__ == "__main__":
    unittest.main()
