import json
from functools import lru_cache
from uuid import UUID

import boto3
from botocore.client import BaseClient

from app.core.config import settings


@lru_cache
def get_sqs_client() -> BaseClient:
    return boto3.client(
        "sqs",
        endpoint_url=settings.sqs_endpoint_url,
        region_name=settings.aws_region,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
    )


def enqueue_processing_job(session_id: UUID, media_file_id: UUID | None = None) -> str | None:
    """Enqueue a session processing job. Returns SQS message id when sent."""
    payload = {
        "session_id": str(session_id),
        "pipeline_version": settings.pipeline_version,
    }
    if media_file_id is not None:
        payload["media_file_id"] = str(media_file_id)

    client = get_sqs_client()
    response = client.send_message(
        QueueUrl=settings.sqs_queue_url,
        MessageBody=json.dumps(payload),
    )
    return response.get("MessageId")
