import json
import logging
from typing import Any

from app.core.config import settings
from app.services import queue_service
from app.services.analysis_processor import JobProcessingError, process_session_job, validate_job_payload
from app.db.session import SessionLocal

logger = logging.getLogger(__name__)


def deserialize_message_body(body: str) -> dict[str, Any]:
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise JobProcessingError("Invalid JSON in queue message") from exc
    if not isinstance(data, dict):
        raise JobProcessingError("Queue message body must be a JSON object")
    return data


def handle_message(body: str) -> None:
    payload = deserialize_message_body(body)
    session_id, media_file_id, pipeline_version = validate_job_payload(payload)

    db = SessionLocal()
    try:
        job = process_session_job(
            db,
            session_id=session_id,
            media_file_id=media_file_id,
            pipeline_version=pipeline_version,
        )
        db.commit()
        logger.info(
            "Completed analysis job %s for session %s (status=%s)",
            job.id,
            session_id,
            job.status,
        )
    except JobProcessingError as exc:
        db.rollback()
        logger.error("Job failed for session %s: %s", session_id, exc.message)
        raise
    except Exception:
        db.rollback()
        logger.exception("Unexpected error processing session %s", session_id)
        raise
    finally:
        db.close()


def poll_once(*, wait_seconds: int = 20, max_messages: int = 1) -> int:
    client = queue_service.get_sqs_client()
    response = client.receive_message(
        QueueUrl=settings.sqs_queue_url,
        MaxNumberOfMessages=max_messages,
        WaitTimeSeconds=wait_seconds,
        MessageAttributeNames=["All"],
    )
    messages = response.get("Messages", [])
    processed = 0

    for message in messages:
        receipt_handle = message["ReceiptHandle"]
        body = message.get("Body", "")
        try:
            handle_message(body)
            client.delete_message(
                QueueUrl=settings.sqs_queue_url,
                ReceiptHandle=receipt_handle,
            )
            processed += 1
        except JobProcessingError:
            client.delete_message(
                QueueUrl=settings.sqs_queue_url,
                ReceiptHandle=receipt_handle,
            )
            processed += 1

    return processed
