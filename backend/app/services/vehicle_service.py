from uuid import UUID

from sqlalchemy.orm import Session

from app.models import User, Vehicle
from app.schemas.vehicle import VehicleRead
from app.services.access import get_accessible_vehicle, vehicle_query_for_user


def list_vehicles(db: Session, user: User, *, active_only: bool = True) -> list[VehicleRead]:
    stmt = vehicle_query_for_user(user).order_by(Vehicle.registration)
    if active_only:
        stmt = stmt.where(Vehicle.is_active.is_(True))
    rows = db.scalars(stmt).all()
    return [VehicleRead.model_validate(row) for row in rows]


def get_vehicle(db: Session, user: User, vehicle_id: UUID) -> VehicleRead:
    vehicle = get_accessible_vehicle(db, user, vehicle_id)
    return VehicleRead.model_validate(vehicle)
