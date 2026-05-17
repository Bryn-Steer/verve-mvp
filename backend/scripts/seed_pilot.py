#!/usr/bin/env python3
"""
Seed pilot data for local development and demos.

Run from backend/ with venv active:
    python scripts/seed_pilot.py
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    ConsentMethod,
    ConsentRecord,
    ConsentRecordStatus,
    ConsentStatus,
    DrivingSchool,
    LearnerProfile,
    User,
    UserRole,
    Vehicle,
)

PILOT_PASSWORD = "PilotTest2026!"

SCHOOL_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
VERVE_ADMIN_ID = uuid.UUID("22222222-2222-2222-2222-222222222221")
SCHOOL_ADMIN_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
INSTRUCTOR_ID = uuid.UUID("22222222-2222-2222-2222-222222222223")
LEARNER_ALEX_ID = uuid.UUID("33333333-3333-3333-3333-333333333331")
LEARNER_SAM_ID = uuid.UUID("33333333-3333-3333-3333-333333333332")
VEHICLE_ID = uuid.UUID("44444444-4444-4444-4444-444444444441")


def seed() -> None:
    db = SessionLocal()
    try:
        existing = db.scalar(select(DrivingSchool).where(DrivingSchool.id == SCHOOL_ID))
        if existing:
            print("Pilot data already exists. Skipping seed.")
            return

        school = DrivingSchool(
            id=SCHOOL_ID,
            name="Pilot Driving School",
            pilot_code="PILOT-001",
            settings={
                "retention_raw_days": 30,
                "retention_analytics_days": 365,
            },
        )
        db.add(school)

        password_hash = hash_password(PILOT_PASSWORD)

        verve_admin = User(
            id=VERVE_ADMIN_ID,
            driving_school_id=SCHOOL_ID,
            email="verve.admin@verve-pilot.co.uk",
            password_hash=password_hash,
            role=UserRole.VERVE_ADMIN,
            full_name="Verve Admin",
        )
        school_admin = User(
            id=SCHOOL_ADMIN_ID,
            driving_school_id=SCHOOL_ID,
            email="school.admin@pilot-school.co.uk",
            password_hash=password_hash,
            role=UserRole.SCHOOL_ADMIN,
            full_name="Sarah Mitchell",
        )
        instructor = User(
            id=INSTRUCTOR_ID,
            driving_school_id=SCHOOL_ID,
            email="instructor@pilot-school.co.uk",
            password_hash=password_hash,
            role=UserRole.INSTRUCTOR,
            full_name="Jane Smith",
        )
        db.add_all([verve_admin, school_admin, instructor])

        vehicle = Vehicle(
            id=VEHICLE_ID,
            driving_school_id=SCHOOL_ID,
            registration="AB12 CDE",
            car_id="CAR-03",
            dashcam_ssid="DASH-CAR03",
            is_active=True,
        )
        db.add(vehicle)

        learner_alex = LearnerProfile(
            id=LEARNER_ALEX_ID,
            driving_school_id=SCHOOL_ID,
            instructor_id=INSTRUCTOR_ID,
            full_name="Alex Taylor",
            email="alex.taylor@example.co.uk",
            consent_status=ConsentStatus.GRANTED,
        )
        learner_sam = LearnerProfile(
            id=LEARNER_SAM_ID,
            driving_school_id=SCHOOL_ID,
            instructor_id=INSTRUCTOR_ID,
            full_name="Sam Patel",
            consent_status=ConsentStatus.PENDING,
        )
        db.add_all([learner_alex, learner_sam])

        consent = ConsentRecord(
            learner_id=LEARNER_ALEX_ID,
            status=ConsentRecordStatus.GRANTED,
            method=ConsentMethod.IN_APP,
            recorded_by_user_id=INSTRUCTOR_ID,
            notes="Recorded during pilot onboarding.",
        )
        db.add(consent)

        db.commit()
        print("Pilot data seeded successfully.")
        print()
        print("Login accounts (password for all):")
        print(f"  Password: {PILOT_PASSWORD}")
        print("  Verve admin:    verve.admin@verve-pilot.co.uk")
        print("  School admin:   school.admin@pilot-school.co.uk")
        print("  Instructor:     instructor@pilot-school.co.uk")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
