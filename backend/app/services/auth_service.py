from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import invalid_credentials
from app.core.security import verify_password
from app.models import User


def authenticate_user(db: Session, email: str, password: str) -> User:
    normalised_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalised_email))
    if user is None or not user.is_active:
        raise invalid_credentials()
    if not verify_password(password, user.password_hash):
        raise invalid_credentials()

    user.last_login_at = datetime.now(UTC)
    db.flush()
    db.refresh(user)
    return user
