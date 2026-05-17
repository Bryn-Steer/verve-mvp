from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.enum_utils import enum_value
from app.core.exceptions import consent_required, invalid_session_state, school_mismatch
from app.models import LearnerProfile, Session, User, Vehicle
from app.models.enums import ConsentStatus, ProcessingStatus, SessionStatus, UploadStatus
from app.schemas.session import (
    SessionCreate,
    SessionCreateResponse,
    SessionDetailRead,
    SessionEnd,
    SessionEndResponse,
    SessionLearnerSummary,
    SessionListItem,
    SessionVehicleSummary,
)
from app.services.access import (
    can_access_session,
    get_accessible_session,
    is_instructor,
    is_verve_admin,
    session_query_for_user,
)


def _resolve_session_instructor(user: User, learner: LearnerProfile) -> UUID:
    if is_instructor(user):
        return user.id
    return learner.instructor_id


def create_session(db: Session, user: User, payload: SessionCreate) -> SessionCreateResponse:
    learner = db.get(LearnerProfile, payload.learner_id)
    vehicle = db.get(Vehicle, payload.vehicle_id)

    if learner is None or vehicle is None:
        from app.core.exceptions import not_found

        raise not_found("Learner or vehicle")

    if learner.driving_school_id != vehicle.driving_school_id:
        raise school_mismatch()

    if enum_value(learner.consent_status) != enum_value(ConsentStatus.GRANTED):
        raise consent_required()

    if is_instructor(user):
        if learner.instructor_id != user.id or learner.driving_school_id != user.driving_school_id:
            from app.core.exceptions import forbidden

            raise forbidden()
    elif user.driving_school_id != learner.driving_school_id and not is_verve_admin(user):
        from app.core.exceptions import forbidden

        raise forbidden()

    instructor_id = _resolve_session_instructor(user, learner)
    now = datetime.now(UTC)

    session = Session(
        driving_school_id=learner.driving_school_id,
        learner_id=learner.id,
        instructor_id=instructor_id,
        vehicle_id=vehicle.id,
        start_time=now,
        status=SessionStatus.RECORDING,
    )
    db.add(session)
    db.flush()
    return SessionCreateResponse.model_validate(session)


def list_sessions(
    db: Session,
    user: User,
    *,
    learner_id: UUID | None = None,
    status: SessionStatus | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[SessionListItem], int]:
    allowed_ids = session_query_for_user(user).with_only_columns(Session.id).subquery()
    stmt = (
        select(Session, LearnerProfile, Vehicle)
        .join(LearnerProfile, Session.learner_id == LearnerProfile.id)
        .join(Vehicle, Session.vehicle_id == Vehicle.id)
        .where(Session.id.in_(select(allowed_ids.c.id)))
    )
    if learner_id is not None:
        stmt = stmt.where(Session.learner_id == learner_id)
    if status is not None:
        stmt = stmt.where(Session.status == enum_value(status))
    if from_time is not None:
        stmt = stmt.where(Session.start_time >= from_time)
    if to_time is not None:
        stmt = stmt.where(Session.start_time <= to_time)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(Session.start_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        SessionListItem(
            id=session.id,
            learner_id=session.learner_id,
            learner_name=learner.full_name,
            instructor_id=session.instructor_id,
            vehicle_id=session.vehicle_id,
            vehicle_registration=vehicle.registration,
            status=SessionStatus(enum_value(session.status)),
            upload_status=UploadStatus(enum_value(session.upload_status)),
            processing_status=ProcessingStatus(enum_value(session.processing_status)),
            start_time=session.start_time,
            end_time=session.end_time,
            duration_seconds=session.duration_seconds,
        )
        for session, learner, vehicle in rows
    ]
    return items, total


def get_session(db: Session, user: User, session_id: UUID) -> SessionDetailRead:
    session = db.scalar(
        select(Session)
        .where(Session.id == session_id)
        .options(joinedload(Session.learner), joinedload(Session.vehicle))
    )
    if session is None or not can_access_session(user, session):
        from app.core.exceptions import not_found

        raise not_found("Session")

    return SessionDetailRead(
        id=session.id,
        learner=SessionLearnerSummary(id=session.learner.id, full_name=session.learner.full_name),
        vehicle=SessionVehicleSummary(
            id=session.vehicle.id,
            registration=session.vehicle.registration,
        ),
        instructor_id=session.instructor_id,
        status=SessionStatus(enum_value(session.status)),
        upload_status=UploadStatus(enum_value(session.upload_status)),
        processing_status=ProcessingStatus(enum_value(session.processing_status)),
        processing_error=session.processing_error,
        start_time=session.start_time,
        end_time=session.end_time,
        duration_seconds=session.duration_seconds,
        has_summary=False,
    )


def end_session(db: Session, user: User, session_id: UUID, payload: SessionEnd) -> SessionEndResponse:
    session = get_accessible_session(db, user, session_id)

    if enum_value(session.status) != enum_value(SessionStatus.RECORDING):
        raise invalid_session_state("Only a recording session can be ended.")

    end_time = payload.end_time or datetime.now(UTC)
    if end_time.tzinfo is None:
        end_time = end_time.replace(tzinfo=UTC)

    session.end_time = end_time
    session.status = SessionStatus.UPLOADING
    duration = int((end_time - session.start_time).total_seconds())
    session.duration_seconds = max(duration, 0)
    db.flush()

    return SessionEndResponse(
        id=session.id,
        status=SessionStatus(enum_value(session.status)),
        end_time=session.end_time,
        duration_seconds=session.duration_seconds,
    )
