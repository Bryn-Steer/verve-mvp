from fastapi import APIRouter

from app.api.deps import DbSession
from app.core.config import settings
from app.core.enum_utils import enum_value
from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, LoginResponse, UserSummary
from app.services.auth_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: DbSession) -> LoginResponse:
    user = authenticate_user(db, body.email, body.password)
    db.commit()
    access_token = create_access_token(
        user_id=user.id,
        role=enum_value(user.role),
        driving_school_id=user.driving_school_id,
    )
    return LoginResponse(
        access_token=access_token,
        expires_in=settings.jwt_expire_seconds,
        user=UserSummary.model_validate(user),
    )
