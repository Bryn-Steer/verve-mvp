from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enum_utils import enum_value
from app.models import ConsentRecord
from app.models.enums import ConsentRecordStatus, ConsentStatus
from app.schemas.consent import ConsentCreate, ConsentListRead, ConsentRead, ConsentRecordRead
from app.services.access import ensure_instructor_owns_learner, get_accessible_learner, is_instructor


def _map_learner_consent_status(record_status: ConsentRecordStatus) -> ConsentStatus:
    if enum_value(record_status) == enum_value(ConsentRecordStatus.GRANTED):
        return ConsentStatus.GRANTED
    return ConsentStatus.REVOKED


def get_consent_history(db: Session, user, learner_id: UUID) -> ConsentListRead:
    learner = get_accessible_learner(db, user, learner_id)
    records = db.scalars(
        select(ConsentRecord)
        .where(ConsentRecord.learner_id == learner_id)
        .order_by(ConsentRecord.recorded_at.desc())
    ).all()
    return ConsentListRead(
        learner_id=learner.id,
        current_consent_status=ConsentStatus(enum_value(learner.consent_status)),
        records=[ConsentRecordRead.model_validate(r) for r in records],
    )


def record_consent(db: Session, user, learner_id: UUID, payload: ConsentCreate) -> ConsentRead:
    learner = get_accessible_learner(db, user, learner_id)
    if is_instructor(user):
        ensure_instructor_owns_learner(user, learner)

    record = ConsentRecord(
        learner_id=learner.id,
        status=payload.status,
        method=payload.method,
        recorded_by_user_id=user.id,
        notes=payload.notes,
    )
    db.add(record)
    learner.consent_status = _map_learner_consent_status(payload.status)
    db.flush()
    db.refresh(record)

    return ConsentRead(
        learner_id=learner.id,
        consent_status=ConsentStatus(enum_value(learner.consent_status)),
        consent_record_id=record.id,
        recorded_at=record.recorded_at,
    )
