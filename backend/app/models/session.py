import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ProcessingStatus, SessionStatus, UploadStatus
from app.models.mixins import TimestampMixin


class Session(Base, TimestampMixin):
    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_instructor_id_start_time", "instructor_id", "start_time"),
        Index("ix_sessions_learner_id_start_time", "learner_id", "start_time"),
        Index("ix_sessions_school_status_start_time", "driving_school_id", "status", "start_time"),
        Index("ix_sessions_status_processing_status", "status", "processing_status"),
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
    learner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("learner_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[SessionStatus] = mapped_column(String(24), nullable=False)
    upload_status: Mapped[UploadStatus] = mapped_column(
        String(24),
        nullable=False,
        default=UploadStatus.PENDING,
    )
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        String(24),
        nullable=False,
        default=ProcessingStatus.PENDING,
    )
    processing_error: Mapped[str | None] = mapped_column(String(64), nullable=True)
    processing_error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    pipeline_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    driving_school: Mapped["DrivingSchool"] = relationship(back_populates="sessions")
    learner: Mapped["LearnerProfile"] = relationship(back_populates="sessions")
    instructor: Mapped["User"] = relationship(
        back_populates="sessions",
        foreign_keys=[instructor_id],
    )
    vehicle: Mapped["Vehicle"] = relationship(back_populates="sessions")
    media_files: Mapped[list["MediaFile"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    analysis_jobs: Mapped[list["AnalysisJob"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    summary: Mapped["SessionSummary | None"] = relationship(
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )
