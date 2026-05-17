from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enum_utils import enum_value
from app.models import AnalysisJob, Session, User
from app.models.enums import AnalysisJobStatus, ProcessingStatus, SessionStatus
from app.schemas.analysis import AnalysisResultRead, RiskEventRead, SessionAnalysisResponse
from app.services.access import get_accessible_session


def _map_public_status(session: Session, job: AnalysisJob | None) -> str:
    if job and enum_value(job.status) == enum_value(AnalysisJobStatus.FAILED):
        return "failed"
    if job and enum_value(job.status) == enum_value(AnalysisJobStatus.COMPLETED):
        return "completed"
    if enum_value(session.status) == enum_value(SessionStatus.COMPLETE) and session.summary:
        return "completed"
    if enum_value(session.status) in (
        enum_value(SessionStatus.PROCESSING),
        enum_value(SessionStatus.UPLOADING),
    ):
        proc = enum_value(session.processing_status)
        if proc in (enum_value(ProcessingStatus.QUEUED), enum_value(ProcessingStatus.RUNNING)):
            return "processing"
    if job and enum_value(job.status) in (
        enum_value(AnalysisJobStatus.QUEUED),
        enum_value(AnalysisJobStatus.PROCESSING),
    ):
        return "processing"
    return "pending"


def _result_from_job(job: AnalysisJob) -> AnalysisResultRead:
    data = job.result or {}
    risk_events = [
        RiskEventRead.model_validate(event) for event in data.get("risk_events", [])
    ]
    return AnalysisResultRead(
        session_id=job.session_id,
        overall_score=int(data.get("overall_score", 0)),
        focus_score=data.get("focus_score"),
        smoothness_score=data.get("smoothness_score"),
        following_distance_score=data.get("following_distance_score"),
        risk_events=risk_events,
        observations=list(data.get("observations", [])),
        coaching_points=list(data.get("coaching_points", [])),
        confidence_score=float(data.get("confidence_score", 0.0)),
        processing_version=str(data.get("processing_version", job.processing_version)),
    )


def get_session_analysis(db: Session, user: User, session_id: UUID) -> SessionAnalysisResponse:
    session = get_accessible_session(db, user, session_id)
    job = db.scalar(
        select(AnalysisJob)
        .where(AnalysisJob.session_id == session_id)
        .order_by(AnalysisJob.queued_at.desc())
    )

    public_status = _map_public_status(session, job)

    if public_status == "completed" and job and job.result:
        return SessionAnalysisResponse(
            session_id=session.id,
            status="completed",
            session_status=SessionStatus(enum_value(session.status)),
            processing_status=ProcessingStatus(enum_value(session.processing_status)),
            analysis_job_status=AnalysisJobStatus(enum_value(job.status)),
            analysis=_result_from_job(job),
            completed_at=job.completed_at,
        )

    if public_status == "failed":
        return SessionAnalysisResponse(
            session_id=session.id,
            status="failed",
            session_status=SessionStatus(enum_value(session.status)),
            processing_status=ProcessingStatus(enum_value(session.processing_status)),
            analysis_job_status=AnalysisJobStatus(enum_value(job.status)) if job else None,
            error_message=job.error_message if job else session.processing_error,
            message="We could not prepare this lesson report. Please contact support if this continues.",
        )

    if public_status == "processing":
        return SessionAnalysisResponse(
            session_id=session.id,
            status="processing",
            session_status=SessionStatus(enum_value(session.status)),
            processing_status=ProcessingStatus(enum_value(session.processing_status)),
            analysis_job_status=AnalysisJobStatus(enum_value(job.status)) if job else None,
            message="Your lesson report is still being prepared.",
        )

    return SessionAnalysisResponse(
        session_id=session.id,
        status="pending",
        session_status=SessionStatus(enum_value(session.status)),
        processing_status=ProcessingStatus(enum_value(session.processing_status)),
        analysis_job_status=AnalysisJobStatus(enum_value(job.status)) if job else None,
        message="Analysis has not started yet for this session.",
    )
