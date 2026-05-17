from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import MediaFileType, ProcessingStatus, SessionStatus, UploadStatus


class UploadFileInitRequest(BaseModel):
    file_type: MediaFileType
    content_type: str = Field(min_length=1, max_length=128)
    byte_size: int | None = Field(default=None, ge=0)
    checksum_sha256: str | None = Field(default=None, max_length=64)


class UploadInitRequest(BaseModel):
    files: list[UploadFileInitRequest] = Field(min_length=1)


class PresignedUploadItem(BaseModel):
    file_type: MediaFileType
    media_file_id: UUID
    s3_key: str
    storage_key: str
    upload_url: str
    method: str = "PUT"
    headers: dict[str, str]


class UploadInitResponse(BaseModel):
    session_id: UUID
    expires_at: datetime
    uploads: list[PresignedUploadItem]


class UploadFileCompleteRequest(BaseModel):
    file_type: MediaFileType
    etag: str | None = None
    byte_size: int | None = Field(default=None, ge=0)
    checksum_sha256: str | None = Field(default=None, max_length=64)


class UploadCompleteRequest(BaseModel):
    files: list[UploadFileCompleteRequest] = Field(min_length=1)


class UploadCompleteResponse(BaseModel):
    id: UUID
    status: SessionStatus
    upload_status: UploadStatus
    processing_status: ProcessingStatus
