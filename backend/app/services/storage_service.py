from functools import lru_cache

import boto3
from botocore.client import BaseClient
from botocore.config import Config

from app.core.config import settings

FILE_TYPE_EXTENSIONS: dict[str, str] = {
    "road_video": "mp4",
    "cabin_video": "mp4",
    "telemetry_json": "json",
}


def build_storage_key(*, school_id: str, session_id: str, file_type: str) -> str:
    extension = FILE_TYPE_EXTENSIONS.get(file_type, "bin")
    return f"schools/{school_id}/sessions/{session_id}/{file_type}.{extension}"


@lru_cache
def get_s3_client() -> BaseClient:
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
        region_name=settings.s3_region,
        use_ssl=settings.s3_use_ssl,
        config=Config(signature_version="s3v4"),
    )


def generate_presigned_put_url(
    *,
    storage_key: str,
    content_type: str,
    expires_in: int | None = None,
) -> str:
    expiry = expires_in or settings.presign_expiry_seconds
    client = get_s3_client()
    return client.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": settings.s3_bucket_name,
            "Key": storage_key,
            "ContentType": content_type,
        },
        ExpiresIn=expiry,
        HttpMethod="PUT",
    )
