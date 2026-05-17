from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

BCRYPT_ROUNDS = 12


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def create_access_token(
    *,
    user_id: UUID,
    role: str,
    driving_school_id: UUID,
    expires_delta: timedelta | None = None,
) -> str:
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(seconds=settings.jwt_expire_seconds)
    )
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "school_id": str(driving_school_id),
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def get_token_subject(token: str) -> UUID:
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        if not subject:
            raise JWTError("Token missing subject")
        return UUID(subject)
    except (JWTError, ValueError) as exc:
        raise JWTError("Invalid token") from exc
