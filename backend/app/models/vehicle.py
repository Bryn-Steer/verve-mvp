import uuid

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin


class Vehicle(Base, CreatedAtMixin):
    __tablename__ = "vehicles"
    __table_args__ = (
        UniqueConstraint("driving_school_id", "registration", name="uq_vehicles_school_registration"),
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
    registration: Mapped[str] = mapped_column(String(16), nullable=False)
    car_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dashcam_ssid: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    driving_school: Mapped["DrivingSchool"] = relationship(back_populates="vehicles")
    sessions: Mapped[list["Session"]] = relationship(back_populates="vehicle")
