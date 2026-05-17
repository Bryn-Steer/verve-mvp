from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enum_utils import enum_value
from app.core.exceptions import forbidden, incomplete_upload, invalid_session_state, not_found
from app.models import AnalysisJob, MediaFile, Session, User
from app.models.enums import (
    AnalysisJobStatus,
    MediaFileType,
    MediaFileUploadStatus,
    ProcessingStatus,
    SessionStatus,
    UploadStatus,
)
from app.schemas.upload import (
    PresignedUploadItem,
    UploadCompleteRequest,
    UploadCompleteResponse,
    UploadInitRequest,
    UploadInitResponse,
)
from app.services import queue_service, storage_service
from app.services.access import ensure_session_instructor, get_accessible_session

REQUIRED_FILE_TYPES = {
    MediaFileType.ROAD_VIDEO,
    MediaFileType.CABIN_VIDEO,
    MediaFileType.TELEMETRY_JSON,
}


def _assert_uploadable_session(session: Session) -> None:
    if enum_value(session.status) != enum_value(SessionStatus.UPLOADING):
        raise invalid_session_state("Session must be in uploading status before files can be uploaded.")


def _get_media_file_for_session(
    db: Session,
    session_id: UUID,
    file_type: MediaFileType,
) -> MediaFile | None:
    return db.scalar(
        select(MediaFile).where(
            MediaFile.session_id == session_id,
            MediaFile.file_type == enum_value(file_type),
        )
    )


def init_upload(
    db: Session,
    user: User,
    session_id: UUID,
    payload: UploadInitRequest,
) -> UploadInitResponse:
    session = get_accessible_session(db, user, session_id)
    ensure_session_instructor(user, session)
    _assert_uploadable_session(session)

    expires_at = datetime.now(UTC) + timedelta(seconds=settings.presign_expiry_seconds)
    uploads: list[PresignedUploadItem] = []

    for file_req in payload.files:
        existing = _get_media_file_for_session(db, session.id, file_req.file_type)
        if existing and enum_value(existing.upload_status) == enum_value(MediaFileUploadStatus.COMPLETE):
            continue

        storage_key = storage_service.build_storage_key(
            school_id=str(session.driving_school_id),
            session_id=str(session.id),
            file_type=enum_value(file_req.file_type),
        )

        if existing is None:
            media_file = MediaFile(
                session_id=session.id,
                file_type=file_req.file_type,
                s3_key=storage_key,
                content_type=file_req.content_type,
                byte_size=file_req.byte_size,
                checksum_sha256=file_req.checksum_sha256,
                upload_status=MediaFileUploadStatus.UPLOADING,
            )
            db.add(media_file)
            db.flush()
        else:
            media_file = existing
            media_file.s3_key = storage_key
            media_file.content_type = file_req.content_type
            media_file.byte_size = file_req.byte_size
            media_file.checksum_sha256 = file_req.checksum_sha256
            media_file.upload_status = MediaFileUploadStatus.UPLOADING
            db.flush()

        upload_url = storage_service.generate_presigned_put_url(
            storage_key=storage_key,
            content_type=file_req.content_type,
        )

        uploads.append(
            PresignedUploadItem(
                file_type=file_req.file_type,
                media_file_id=media_file.id,
                s3_key=storage_key,
                storage_key=storage_key,
                upload_url=upload_url,
                method="PUT",
                headers={"Content-Type": file_req.content_type},
            )
        )

    if session.upload_status == UploadStatus.PENDING:
        session.upload_status = UploadStatus.PARTIAL

    db.flush()
    return UploadInitResponse(session_id=session.id, expires_at=expires_at, uploads=uploads)


def complete_upload(
    db: Session,
    user: User,
    session_id: UUID,
    payload: UploadCompleteRequest,
) -> UploadCompleteResponse:
    session = get_accessible_session(db, user, session_id)
    ensure_session_instructor(user, session)
    _assert_uploadable_session(session)

    for file_req in payload.files:
        media_file = _get_media_file_for_session(db, session.id, file_req.file_type)
        if media_file is None:
            raise not_found("Media file")

        if media_file.session_id != session.id:
            raise forbidden()

        media_file.upload_status = MediaFileUploadStatus.COMPLETE
        media_file.etag = file_req.etag
        if file_req.byte_size is not None:
            media_file.byte_size = file_req.byte_size
        if file_req.checksum_sha256 is not None:
            media_file.checksum_sha256 = file_req.checksum_sha256
        media_file.uploaded_at = datetime.now(UTC)

    db.flush()

    all_media = db.scalars(select(MediaFile).where(MediaFile.session_id == session.id)).all()
    completed_types = {
        MediaFileType(enum_value(m.file_type))
        for m in all_media
        if enum_value(m.upload_status) == enum_value(MediaFileUploadStatus.COMPLETE)
    }

    if not REQUIRED_FILE_TYPES.issubset(completed_types):
        session.upload_status = UploadStatus.PARTIAL
        db.flush()
        raise incomplete_upload()

    session.upload_status = UploadStatus.COMPLETE
    session.status = SessionStatus.PROCESSING
    session.processing_status = ProcessingStatus.QUEUED
    session.pipeline_version = settings.pipeline_version
    db.flush()

    primary_media = next(
        (m for m in all_media if enum_value(m.file_type) == enum_value(MediaFileType.ROAD_VIDEO)),
        all_media[0] if all_media else None,
    )
    now = datetime.now(UTC)
    db.add(
        AnalysisJob(
            session_id=session.id,
            media_file_id=primary_media.id if primary_media else None,
            status=AnalysisJobStatus.QUEUED,
            processing_version=settings.pipeline_version,
            queued_at=now,
        )
    )
    db.flush()

    queue_service.enqueue_processing_job(
        session.id,
        primary_media.id if primary_media else None,
    )

    return UploadCompleteResponse(
        id=session.id,
        status=SessionStatus(enum_value(session.status)),
        upload_status=UploadStatus(enum_value(session.upload_status)),
        processing_status=ProcessingStatus(enum_value(session.processing_status)),
    )
