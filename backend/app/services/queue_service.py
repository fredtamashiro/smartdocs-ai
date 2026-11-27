from rq import Callback, Queue
from redis import Redis

from app.config import get_settings
from app.services.processing_job_service import (
    STATUS_COMPLETED,
    STATUS_FAILED,
    get_processing_job,
    update_processing_job,
)
from app.services.uploaded_file_service import delete_uploaded_file_from_db

settings = get_settings()

redis_connection = Redis.from_url(settings.redis_url)
smart_ingest_queue = Queue("smart_ingest", connection=redis_connection)


def mark_smart_ingest_failed(job, _connection, _exc_type, _exc_value, _traceback):
    """Reflect failures that happen before the ingest function can run."""
    job_id = job.args[0]
    processing_job = get_processing_job(job_id)
    if processing_job["status"] in {STATUS_COMPLETED, STATUS_FAILED}:
        return

    update_processing_job(
        job_id,
        {
            "status": STATUS_FAILED,
            "current_step": "Erro no processamento",
            "error": "Falha no worker. Consulte os logs do processamento.",
        },
    )
    uploaded_file_id = (processing_job.get("payload") or {}).get("uploaded_file_id")
    if uploaded_file_id:
        delete_uploaded_file_from_db(uploaded_file_id)


def enqueue_smart_ingest_job(
    job_id: str,
    saved_file: dict,
    theme_id: str,
    chunk_size: int,
    chunk_overlap: int,
    batch_size: int,
):
    return smart_ingest_queue.enqueue(
        "app.workers.smart_ingest_worker.run_smart_ingest_job",
        job_id,
        saved_file,
        theme_id,
        chunk_size,
        chunk_overlap,
        batch_size,
        job_timeout=60 * 60,
        on_failure=Callback(mark_smart_ingest_failed),
    )
