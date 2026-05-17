from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.deps import DbSession, StaffUser
from app.models.enums import ConsentStatus
from app.schemas.common import PaginatedResponse
from app.schemas.consent import ConsentCreate, ConsentListRead, ConsentRead
from app.schemas.learner import LearnerCreate, LearnerDetailRead, LearnerRead, LearnerUpdate
from app.services import consent_service, learner_service

router = APIRouter(prefix="/learners", tags=["learners"])


@router.get("", response_model=PaginatedResponse[LearnerRead])
def list_learners(
    db: DbSession,
    current_user: StaffUser,
    consent_status: ConsentStatus | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[LearnerRead]:
    items, total = learner_service.list_learners(
        db,
        current_user,
        consent_status=consent_status,
        q=q,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(items=items, page=page, page_size=page_size, total=total)


@router.post("", response_model=LearnerRead, status_code=status.HTTP_201_CREATED)
def create_learner(
    body: LearnerCreate,
    db: DbSession,
    current_user: StaffUser,
) -> LearnerRead:
    learner = learner_service.create_learner(db, current_user, body)
    db.commit()
    return learner


@router.get("/{learner_id}", response_model=LearnerDetailRead)
def get_learner(
    learner_id: UUID,
    db: DbSession,
    current_user: StaffUser,
) -> LearnerDetailRead:
    return learner_service.get_learner(db, current_user, learner_id)


@router.patch("/{learner_id}", response_model=LearnerRead)
def update_learner(
    learner_id: UUID,
    body: LearnerUpdate,
    db: DbSession,
    current_user: StaffUser,
) -> LearnerRead:
    learner = learner_service.update_learner(db, current_user, learner_id, body)
    db.commit()
    return learner


@router.get("/{learner_id}/consent", response_model=ConsentListRead)
def get_learner_consent(
    learner_id: UUID,
    db: DbSession,
    current_user: StaffUser,
) -> ConsentListRead:
    return consent_service.get_consent_history(db, current_user, learner_id)


@router.post("/{learner_id}/consent", response_model=ConsentRead)
def record_learner_consent(
    learner_id: UUID,
    body: ConsentCreate,
    db: DbSession,
    current_user: StaffUser,
) -> ConsentRead:
    result = consent_service.record_consent(db, current_user, learner_id, body)
    db.commit()
    return result
