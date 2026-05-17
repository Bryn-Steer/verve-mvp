import uuid
from typing import Any

from sqlalchemy import ForeignKey, SmallInteger
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin


class SessionSummary(Base, CreatedAtMixin):
    __tablename__ = "session_summaries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    overall_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    focus_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    smoothness_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    following_distance_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    top_coaching_points: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    event_counts: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")

    session: Mapped["Session"] = relationship(back_populates="summary")
