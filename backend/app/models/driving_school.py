import uuid
from typing import Any

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin


class DrivingSchool(Base, CreatedAtMixin):
    __tablename__ = "driving_schools"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    pilot_code: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")

    users: Mapped[list["User"]] = relationship(back_populates="driving_school")
    learner_profiles: Mapped[list["LearnerProfile"]] = relationship(back_populates="driving_school")
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="driving_school")
    sessions: Mapped[list["Session"]] = relationship(back_populates="driving_school")
