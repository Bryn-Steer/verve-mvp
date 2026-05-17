import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import UserRole
from app.models.mixins import CreatedAtMixin


class User(Base, CreatedAtMixin):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_driving_school_id_role", "driving_school_id", "role"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    driving_school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driving_schools.id", ondelete="RESTRICT"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(String(32), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    driving_school: Mapped["DrivingSchool"] = relationship(back_populates="users")
    learner_profiles: Mapped[list["LearnerProfile"]] = relationship(
        back_populates="instructor",
        foreign_keys="LearnerProfile.instructor_id",
    )
    sessions: Mapped[list["Session"]] = relationship(
        back_populates="instructor",
        foreign_keys="Session.instructor_id",
    )
    consent_records_recorded: Mapped[list["ConsentRecord"]] = relationship(
        back_populates="recorded_by",
    )
