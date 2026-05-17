from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.enum_utils import enum_value
from app.core.exceptions import forbidden, not_found
from app.models import LearnerProfile, Session, User, Vehicle
from app.models.enums import UserRole


def is_verve_admin(user: User) -> bool:
    return enum_value(user.role) == enum_value(UserRole.VERVE_ADMIN)


def is_school_admin(user: User) -> bool:
    return enum_value(user.role) == enum_value(UserRole.SCHOOL_ADMIN)


def is_instructor(user: User) -> bool:
    return enum_value(user.role) == enum_value(UserRole.INSTRUCTOR)


def can_access_school(user: User, driving_school_id: UUID) -> bool:
    if is_verve_admin(user):
        return True
    return user.driving_school_id == driving_school_id


def learner_query_for_user(user: User) -> Select[tuple[LearnerProfile]]:
    stmt = select(LearnerProfile)
    if is_verve_admin(user):
        return stmt
    stmt = stmt.where(LearnerProfile.driving_school_id == user.driving_school_id)
    if is_instructor(user):
        stmt = stmt.where(LearnerProfile.instructor_id == user.id)
    return stmt


def session_query_for_user(user: User) -> Select[tuple[Session]]:
    stmt = select(Session)
    if is_verve_admin(user):
        return stmt
    stmt = stmt.where(Session.driving_school_id == user.driving_school_id)
    if is_instructor(user):
        stmt = stmt.where(Session.instructor_id == user.id)
    return stmt


def vehicle_query_for_user(user: User) -> Select[tuple[Vehicle]]:
    stmt = select(Vehicle)
    if is_verve_admin(user):
        return stmt
    return stmt.where(Vehicle.driving_school_id == user.driving_school_id)


def get_accessible_learner(db: Session, user: User, learner_id: UUID) -> LearnerProfile:
    learner = db.get(LearnerProfile, learner_id)
    if learner is None or not can_access_learner(user, learner):
        raise not_found("Learner")
    return learner


def can_access_learner(user: User, learner: LearnerProfile) -> bool:
    if not can_access_school(user, learner.driving_school_id):
        return False
    if is_instructor(user):
        return learner.instructor_id == user.id
    return True


def get_accessible_vehicle(db: Session, user: User, vehicle_id: UUID) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or not can_access_vehicle(user, vehicle):
        raise not_found("Vehicle")
    return vehicle


def can_access_vehicle(user: User, vehicle: Vehicle) -> bool:
    return can_access_school(user, vehicle.driving_school_id)


def get_accessible_session(db: Session, user: User, session_id: UUID) -> Session:
    session = db.get(Session, session_id)
    if session is None or not can_access_session(user, session):
        raise not_found("Session")
    return session


def can_access_session(user: User, session: Session) -> bool:
    if not can_access_school(user, session.driving_school_id):
        return False
    if is_instructor(user):
        return session.instructor_id == user.id
    return True


def ensure_instructor_owns_learner(user: User, learner: LearnerProfile) -> None:
    if is_instructor(user) and learner.instructor_id != user.id:
        raise forbidden()


def ensure_session_instructor(user: User, session: Session) -> None:
    """Upload endpoints require the instructor assigned to the session."""
    if session.instructor_id != user.id:
        raise forbidden()
