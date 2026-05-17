from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AnalysisJobStatus, ProcessingStatus, SessionStatus


class RiskEventRead(BaseModel):
    event_type: str
    severity: str
    start_offset_sec: float
    end_offset_sec: float
    confidence: float
    label: str


class AnalysisResultRead(BaseModel):
    session_id: UUID
    overall_score: int
    focus_score: int | None = None
    smoothness_score: int | None = None
    following_distance_score: int | None = None
    risk_events: list[RiskEventRead] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    coaching_points: list[str] = Field(default_factory=list)
    confidence_score: float
    processing_version: str


class SessionAnalysisResponse(BaseModel):
    session_id: UUID
    status: Literal["pending", "processing", "completed", "failed"]
    session_status: SessionStatus | None = None
    processing_status: ProcessingStatus | None = None
    analysis_job_status: AnalysisJobStatus | None = None
    analysis: AnalysisResultRead | None = None
    error_message: str | None = None
    message: str | None = None
    completed_at: datetime | None = None
