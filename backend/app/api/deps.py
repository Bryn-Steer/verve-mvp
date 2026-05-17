from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enum_utils import enum_value
from app.core.exceptions import forbidden, not_authenticated
from app.core.security import get_token_subject
from app.db.session import get_db
from app.models import User
from app.models.enums import UserRole

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


def get_current_user(db: DbSession, credentials: BearerCredentials) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise not_authenticated()

    try:
        user_id = get_token_subject(credentials.credentials)
    except JWTError:
        raise not_authenticated() from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise not_authenticated()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_authenticated_user(current_user: CurrentUser) -> User:
    return current_user


def _require_role(*allowed_roles: UserRole) -> Callable[[User], User]:
    allowed = {enum_value(role) for role in allowed_roles}

    def dependency(current_user: CurrentUser) -> User:
        if enum_value(current_user.role) not in allowed:
            raise forbidden()
        return current_user

    return dependency


def require_instructor(
    current_user: Annotated[User, Depends(_require_role(UserRole.INSTRUCTOR))],
) -> User:
    return current_user


def require_admin(
    current_user: Annotated[
        User,
        Depends(_require_role(UserRole.SCHOOL_ADMIN, UserRole.VERVE_ADMIN)),
    ],
) -> User:
    return current_user


def require_verve_admin(
    current_user: Annotated[User, Depends(_require_role(UserRole.VERVE_ADMIN))],
) -> User:
    return current_user


def require_staff(
    current_user: Annotated[
        User,
        Depends(
            _require_role(
                UserRole.INSTRUCTOR,
                UserRole.SCHOOL_ADMIN,
                UserRole.VERVE_ADMIN,
            )
        ),
    ],
) -> User:
    """Any pilot staff role: instructor, school admin, or Verve admin."""
    return current_user


StaffUser = Annotated[User, Depends(require_staff)]


def user_has_school_access(user: User, driving_school_id: UUID) -> bool:
    if enum_value(user.role) == enum_value(UserRole.VERVE_ADMIN):
        return True
    return user.driving_school_id == driving_school_id
