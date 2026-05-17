from fastapi import HTTPException, status


class APIError(HTTPException):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail={
                "error": {
                    "code": code,
                    "message": message,
                    "details": details or {},
                }
            },
        )


def invalid_credentials() -> APIError:
    return APIError(
        status_code=status.HTTP_401_UNAUTHORIZED,
        code="INVALID_CREDENTIALS",
        message="Email or password incorrect.",
    )


def not_authenticated() -> APIError:
    return APIError(
        status_code=status.HTTP_401_UNAUTHORIZED,
        code="NOT_AUTHENTICATED",
        message="Authentication required.",
    )


def forbidden() -> APIError:
    return APIError(
        status_code=status.HTTP_403_FORBIDDEN,
        code="FORBIDDEN",
        message="You do not have permission to perform this action.",
    )


def not_found(resource: str = "Resource") -> APIError:
    return APIError(
        status_code=status.HTTP_404_NOT_FOUND,
        code="NOT_FOUND",
        message=f"{resource} not found.",
    )


def consent_required() -> APIError:
    return APIError(
        status_code=status.HTTP_409_CONFLICT,
        code="CONSENT_REQUIRED",
        message="Learner consent must be granted before starting a session.",
    )


def invalid_session_state(message: str = "Session is not in a valid state for this action.") -> APIError:
    return APIError(
        status_code=status.HTTP_409_CONFLICT,
        code="INVALID_SESSION_STATE",
        message=message,
    )


def school_mismatch() -> APIError:
    return APIError(
        status_code=status.HTTP_409_CONFLICT,
        code="SCHOOL_MISMATCH",
        message="Learner and vehicle must belong to the same driving school.",
    )


def incomplete_upload(message: str = "All required files must be uploaded before completing.") -> APIError:
    return APIError(
        status_code=status.HTTP_409_CONFLICT,
        code="INCOMPLETE_UPLOAD",
        message=message,
    )
