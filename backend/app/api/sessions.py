from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, StaffUser
from app.models.enums import SessionStatus
from app.schemas.common import PaginatedResponse
from app.schemas.session import (
    SessionCreate,
    SessionCreateResponse,
    SessionDetailRead,
    SessionEnd,
    SessionEndResponse,
    SessionListItem,
)
from app.schemas.analysis import SessionAnalysisResponse
from app.schemas.upload import UploadCompleteRequest, UploadCompleteResponse, UploadInitRequest, UploadInitResponse
from app.services import analysis_service, session_service, upload_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    body: SessionCreate,
    db: DbSession,
    current_user: StaffUser,
) -> SessionCreateResponse:
    session = session_service.create_session(db, current_user, body)
    db.commit()
    return session


@router.get("", response_model=PaginatedResponse[SessionListItem])
def list_sessions(
    db: DbSession,
    current_user: StaffUser,
    learner_id: UUID | None = None,
    status: SessionStatus | None = None,
    from_time: datetime | None = Query(default=None, alias="from"),
    to_time: datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[SessionListItem]:
    items, total = session_service.list_sessions(
        db,
        current_user,
        learner_id=learner_id,
        status=status,
        from_time=from_time,
        to_time=to_time,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(items=items, page=page, page_size=page_size, total=total)


@router.get("/{session_id}", response_model=SessionDetailRead)
def get_session(
    session_id: UUID,
    db: DbSession,
    current_user: StaffUser,
) -> SessionDetailRead:
    return session_service.get_session(db, current_user, session_id)


@router.patch("/{session_id}/end", response_model=SessionEndResponse)
def end_session(
    session_id: UUID,
    db: DbSession,
    current_user: StaffUser,
    body: SessionEnd | None = None,
) -> SessionEndResponse:
    payload = body or SessionEnd()
    result = session_service.end_session(db, current_user, session_id, payload)
    db.commit()
    return result


@router.post("/{session_id}/upload-init", response_model=UploadInitResponse)
def upload_init(
    session_id: UUID,
    body: UploadInitRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> UploadInitResponse:
    result = upload_service.init_upload(db, current_user, session_id, body)
    db.commit()
    return result


@router.patch("/{session_id}/upload-complete", response_model=UploadCompleteResponse)
def upload_complete(
    session_id: UUID,
    body: UploadCompleteRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> UploadCompleteResponse:
    result = upload_service.complete_upload(db, current_user, session_id, body)
    db.commit()
    return result


@router.get("/{session_id}/analysis", response_model=SessionAnalysisResponse)
def get_session_analysis(
    session_id: UUID,
    db: DbSession,
    current_user: StaffUser,
) -> SessionAnalysisResponse:
    return analysis_service.get_session_analysis(db, current_user, session_id)
