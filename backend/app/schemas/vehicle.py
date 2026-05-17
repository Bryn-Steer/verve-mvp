from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class VehicleRead(BaseModel):
    id: UUID
    registration: str
    car_id: str | None = None
    dashcam_ssid: str | None = None
    is_active: bool
    driving_school_id: UUID | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class VehicleListResponse(BaseModel):
    items: list[VehicleRead]
