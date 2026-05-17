from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import ConsentMethod, ConsentRecordStatus, ConsentStatus


class ConsentCreate(BaseModel):
    status: ConsentRecordStatus
    method: ConsentMethod
    notes: str | None = None


class ConsentRead(BaseModel):
    learner_id: UUID
    consent_status: ConsentStatus
    consent_record_id: UUID
    recorded_at: datetime


class ConsentListRead(BaseModel):
    learner_id: UUID
    current_consent_status: ConsentStatus
    records: list["ConsentRecordRead"] = Field(default_factory=list)


class ConsentRecordRead(BaseModel):
    id: UUID
    status: ConsentRecordStatus
    method: ConsentMethod
    recorded_by_user_id: UUID
    recorded_at: datetime
    notes: str | None = None

    model_config = {"from_attributes": True}
