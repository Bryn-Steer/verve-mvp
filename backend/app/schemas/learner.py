from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import ConsentMethod, ConsentRecordStatus, ConsentStatus


class LearnerCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    instructor_id: UUID | None = None


class LearnerUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)


class LearnerRead(BaseModel):
    id: UUID
    full_name: str
    consent_status: ConsentStatus
    instructor_id: UUID
    session_count: int = 0
    last_session_at: datetime | None = None
    created_at: datetime
    email: str | None = None
    phone: str | None = None

    model_config = {"from_attributes": True}


class ConsentHistoryItem(BaseModel):
    id: UUID
    status: ConsentRecordStatus
    method: ConsentMethod
    recorded_by_user_id: UUID
    recorded_at: datetime
    notes: str | None = None

    model_config = {"from_attributes": True}


class LearnerDetailRead(LearnerRead):
    consent_history: list[ConsentHistoryItem] = Field(default_factory=list)
