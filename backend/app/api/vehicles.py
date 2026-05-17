from uuid import UUID

from fastapi import APIRouter

from app.api.deps import DbSession, StaffUser
from app.schemas.vehicle import VehicleListResponse, VehicleRead
from app.services import vehicle_service

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.get("", response_model=VehicleListResponse)
def list_vehicles(
    db: DbSession,
    current_user: StaffUser,
) -> VehicleListResponse:
    items = vehicle_service.list_vehicles(db, current_user)
    return VehicleListResponse(items=items)


@router.get("/{vehicle_id}", response_model=VehicleRead)
def get_vehicle(
    vehicle_id: UUID,
    db: DbSession,
    current_user: StaffUser,
) -> VehicleRead:
    return vehicle_service.get_vehicle(db, current_user, vehicle_id)
