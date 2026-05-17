from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enum_utils import enum_value
from app.core.exceptions import forbidden, not_found
from app.models import LearnerProfile, Session, User
from app.models.enums import ConsentStatus, UserRole
from app.schemas.learner import LearnerCreate, LearnerDetailRead, LearnerRead, LearnerUpdate
from app.services.access import (
    get_accessible_learner,
    is_instructor,
    is_school_admin,
    is_verve_admin,
    learner_query_for_user,
)


def _resolve_instructor_id(db: Session, user: User, payload: LearnerCreate) -> UUID:
    if is_instructor(user):
        return user.id
    if payload.instructor_id is not None:
        instructor = db.get(User, payload.instructor_id)
        if instructor is None or enum_value(instructor.role) != enum_value(UserRole.INSTRUCTOR):
            raise not_found("Instructor")
        if instructor.driving_school_id != user.driving_school_id and not is_verve_admin(user):
            raise forbidden()
        return instructor.id
    raise forbidden()


def _learner_stats(db: Session, learner_id: UUID) -> tuple[int, datetime | None]:
    session_count = db.scalar(
        select(func.count()).select_from(Session).where(Session.learner_id == learner_id)
    )
    last_session_at = db.scalar(
        select(func.max(Session.start_time)).where(Session.learner_id == learner_id)
    )
    return int(session_count or 0), last_session_at


def _to_learner_read(db: Session, learner: LearnerProfile) -> LearnerRead:
    session_count, last_session_at = _learner_stats(db, learner.id)
    return LearnerRead(
        id=learner.id,
        full_name=learner.full_name,
        consent_status=ConsentStatus(enum_value(learner.consent_status)),
        instructor_id=learner.instructor_id,
        session_count=session_count,
        last_session_at=last_session_at,
        created_at=learner.created_at,
        email=learner.email,
        phone=learner.phone,
    )


def list_learners(
    db: Session,
    user: User,
    *,
    consent_status: ConsentStatus | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[LearnerRead], int]:
    stmt = learner_query_for_user(user)
    if consent_status is not None:
        stmt = stmt.where(LearnerProfile.consent_status == enum_value(consent_status))
    if q:
        stmt = stmt.where(LearnerProfile.full_name.ilike(f"%{q.strip()}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(LearnerProfile.full_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_learner_read(db, row) for row in rows], total


def get_learner(db: Session, user: User, learner_id: UUID) -> LearnerDetailRead:
    learner = get_accessible_learner(db, user, learner_id)
    base = _to_learner_read(db, learner)
    history = sorted(learner.consent_records, key=lambda r: r.recorded_at, reverse=True)[:5]
    return LearnerDetailRead(
        **base.model_dump(),
        consent_history=history,
    )


def create_learner(db: Session, user: User, payload: LearnerCreate) -> LearnerRead:
    if not (is_instructor(user) or is_school_admin(user) or is_verve_admin(user)):
        raise forbidden()

    instructor_id = _resolve_instructor_id(db, user, payload)
    instructor = db.get(User, instructor_id)
    assert instructor is not None

    learner = LearnerProfile(
        driving_school_id=instructor.driving_school_id,
        instructor_id=instructor_id,
        full_name=payload.full_name.strip(),
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        consent_status=ConsentStatus.PENDING,
    )
    db.add(learner)
    db.flush()
    return _to_learner_read(db, learner)


def update_learner(
    db: Session,
    user: User,
    learner_id: UUID,
    payload: LearnerUpdate,
) -> LearnerRead:
    learner = get_accessible_learner(db, user, learner_id)
    if is_instructor(user) and learner.instructor_id != user.id:
        raise forbidden()

    if payload.full_name is not None:
        learner.full_name = payload.full_name.strip()
    if payload.email is not None:
        learner.email = str(payload.email)
    if payload.phone is not None:
        learner.phone = payload.phone

    db.flush()
    return _to_learner_read(db, learner)
