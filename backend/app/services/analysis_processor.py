"""Session analysis job processing (invoked by the AI worker and tests)."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.placeholder import generate_placeholder_analysis
from app.core.config import settings
from app.core.enum_utils import enum_value
from app.models import AnalysisJob, Session, SessionSummary
from app.models.enums import (
    AnalysisJobStatus,
    ProcessingStatus,
    SessionStatus,
)


class JobProcessingError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def validate_job_payload(payload: dict) -> tuple[UUID, UUID | None, str]:
    session_id_raw = payload.get("session_id")
    if not session_id_raw:
        raise JobProcessingError("Job payload missing session_id")

    try:
        session_id = UUID(str(session_id_raw))
    except ValueError as exc:
        raise JobProcessingError("Invalid session_id in job payload") from exc

    media_file_id = None
    if payload.get("media_file_id"):
        try:
            media_file_id = UUID(str(payload["media_file_id"]))
        except ValueError as exc:
            raise JobProcessingError("Invalid media_file_id in job payload") from exc

    pipeline_version = str(payload.get("pipeline_version") or settings.pipeline_version)
    return session_id, media_file_id, pipeline_version


def _get_or_create_job(
    db: Session,
    *,
    session_id: UUID,
    media_file_id: UUID | None,
    pipeline_version: str,
) -> AnalysisJob:
    job = db.scalar(
        select(AnalysisJob)
        .where(AnalysisJob.session_id == session_id)
        .order_by(AnalysisJob.queued_at.desc())
    )
    if job is None:
        now = datetime.now(UTC)
        job = AnalysisJob(
            session_id=session_id,
            media_file_id=media_file_id,
            status=AnalysisJobStatus.QUEUED,
            processing_version=pipeline_version,
            queued_at=now,
        )
        db.add(job)
        db.flush()
    return job


def _persist_summary(db: Session, session_id: UUID, result: dict) -> None:
    existing = db.scalar(select(SessionSummary).where(SessionSummary.session_id == session_id))
    coaching_points = result.get("coaching_points", [])[:3]
    event_counts = {
        event.get("event_type", "unknown"): 1
        for event in result.get("risk_events", [])
    }
    if existing:
        existing.overall_score = int(result["overall_score"])
        existing.focus_score = int(result["focus_score"])
        existing.smoothness_score = int(result["smoothness_score"])
        existing.following_distance_score = int(result["following_distance_score"])
        existing.top_coaching_points = coaching_points
        existing.event_counts = event_counts
    else:
        db.add(
            SessionSummary(
                session_id=session_id,
                overall_score=int(result["overall_score"]),
                focus_score=int(result["focus_score"]),
                smoothness_score=int(result["smoothness_score"]),
                following_distance_score=int(result["following_distance_score"]),
                top_coaching_points=coaching_points,
                event_counts=event_counts,
            )
        )


def process_session_job(
    db: Session,
    *,
    session_id: UUID,
    media_file_id: UUID | None = None,
    pipeline_version: str | None = None,
    force_fail: bool = False,
) -> AnalysisJob:
    """
    Run placeholder analysis for a session.

    Updates session, analysis_jobs, and session_summaries rows.
    """
    version = pipeline_version or settings.pipeline_version
    session = db.get(Session, session_id)
    if session is None:
        raise JobProcessingError(f"Session {session_id} not found")

    job = _get_or_create_job(
        db,
        session_id=session_id,
        media_file_id=media_file_id,
        pipeline_version=version,
    )

    now = datetime.now(UTC)
    job.status = AnalysisJobStatus.PROCESSING
    job.started_at = now
    job.error_message = None
    session.status = SessionStatus.PROCESSING
    session.processing_status = ProcessingStatus.RUNNING
    session.pipeline_version = version
    db.flush()

    try:
        if force_fail:
            raise JobProcessingError("Simulated processing failure")

        result = generate_placeholder_analysis(session_id=session_id, processing_version=version)
        job.result = result
        job.status = AnalysisJobStatus.COMPLETED
        job.completed_at = datetime.now(UTC)

        _persist_summary(db, session_id, result)

        session.status = SessionStatus.COMPLETE
        session.processing_status = ProcessingStatus.COMPLETE
        session.processing_error = None
    except JobProcessingError as exc:
        job.status = AnalysisJobStatus.FAILED
        job.error_message = exc.message
        job.completed_at = datetime.now(UTC)
        session.status = SessionStatus.FAILED
        session.processing_status = ProcessingStatus.FAILED
        session.processing_error = "PROCESSING_FAILED"
        session.processing_error_detail = exc.message
        db.flush()
        raise

    db.flush()
    return job


def mark_job_failed(db: Session, job: AnalysisJob, message: str) -> None:
    job.status = AnalysisJobStatus.FAILED
    job.error_message = message
    job.completed_at = datetime.now(UTC)
    session = db.get(Session, job.session_id)
    if session:
        session.status = SessionStatus.FAILED
        session.processing_status = ProcessingStatus.FAILED
        session.processing_error = "PROCESSING_FAILED"
        session.processing_error_detail = message
    db.flush()
