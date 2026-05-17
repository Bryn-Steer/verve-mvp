import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ConsentStatus
from app.models.mixins import TimestampMixin


class LearnerProfile(Base, TimestampMixin):
    __tablename__ = "learner_profiles"
    __table_args__ = (
        Index("ix_learner_profiles_instructor_id_consent_status", "instructor_id", "consent_status"),
        Index("ix_learner_profiles_driving_school_id_full_name", "driving_school_id", "full_name"),
    )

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
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    consent_status: Mapped[ConsentStatus] = mapped_column(
        String(16),
        nullable=False,
        default=ConsentStatus.PENDING,
    )

    driving_school: Mapped["DrivingSchool"] = relationship(back_populates="learner_profiles")
    instructor: Mapped["User"] = relationship(
        back_populates="learner_profiles",
        foreign_keys=[instructor_id],
    )
    consent_records: Mapped[list["ConsentRecord"]] = relationship(back_populates="learner")
    sessions: Mapped[list["Session"]] = relationship(back_populates="learner")
