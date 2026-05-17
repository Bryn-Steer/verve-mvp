from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import ProcessingStatus, SessionStatus, UploadStatus


class SessionCreate(BaseModel):
    learner_id: UUID
    vehicle_id: UUID


class SessionEnd(BaseModel):
    end_time: datetime | None = None


class SessionCreateResponse(BaseModel):
    id: UUID
    learner_id: UUID
    instructor_id: UUID
    vehicle_id: UUID
    status: SessionStatus
    upload_status: UploadStatus
    processing_status: ProcessingStatus
    start_time: datetime
    end_time: datetime | None = None

    model_config = {"from_attributes": True}


class SessionEndResponse(BaseModel):
    id: UUID
    status: SessionStatus
    end_time: datetime
    duration_seconds: int

    model_config = {"from_attributes": True}


class SessionLearnerSummary(BaseModel):
    id: UUID
    full_name: str


class SessionVehicleSummary(BaseModel):
    id: UUID
    registration: str


class SessionListItem(BaseModel):
    id: UUID
    learner_id: UUID
    learner_name: str
    instructor_id: UUID
    vehicle_id: UUID
    vehicle_registration: str
    status: SessionStatus
    upload_status: UploadStatus
    processing_status: ProcessingStatus
    start_time: datetime
    end_time: datetime | None = None
    duration_seconds: int | None = None


class SessionDetailRead(BaseModel):
    id: UUID
    learner: SessionLearnerSummary
    vehicle: SessionVehicleSummary
    instructor_id: UUID
    status: SessionStatus
    upload_status: UploadStatus
    processing_status: ProcessingStatus
    processing_error: str | None = None
    start_time: datetime
    end_time: datetime | None = None
    duration_seconds: int | None = None
    has_summary: bool = False
