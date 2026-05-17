from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.models import DrivingSchool
from app.schemas.auth import MeResponse

router = APIRouter(tags=["users"])


@router.get("/me", response_model=MeResponse)
def me(current_user: CurrentUser, db: DbSession) -> MeResponse:
    school = db.get(DrivingSchool, current_user.driving_school_id)
    school_name = school.name if school else "Unknown school"
    return MeResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        driving_school_id=current_user.driving_school_id,
        driving_school_name=school_name,
    )
