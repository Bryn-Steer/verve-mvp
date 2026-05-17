import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import require_admin, require_instructor, require_verve_admin
from app.core.enum_utils import enum_value
from app.core.security import hash_password
import app.models  # noqa: F401 — register all tables on Base.metadata
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import DrivingSchool, LearnerProfile, User, Vehicle
from app.models.enums import ConsentStatus, UserRole

TEST_PASSWORD = "testpass123"


@pytest.fixture(scope="session")
def engine():
    from app.core.config import settings

    test_engine = create_engine(settings.database_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=test_engine)
    yield test_engine


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def pilot_school(db_session) -> DrivingSchool:
    school = DrivingSchool(name="Test Driving School", pilot_code="TEST-001")
    db_session.add(school)
    db_session.flush()
    return school


@pytest.fixture
def instructor_user(db_session, pilot_school) -> User:
    user = User(
        driving_school_id=pilot_school.id,
        email="test-instructor@pilot-school.co.uk",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.INSTRUCTOR,
        full_name="Test Instructor",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def school_admin_user(db_session, pilot_school) -> User:
    user = User(
        driving_school_id=pilot_school.id,
        email="test-school-admin@pilot-school.co.uk",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.SCHOOL_ADMIN,
        full_name="Test School Admin",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def verve_admin_user(db_session, pilot_school) -> User:
    user = User(
        driving_school_id=pilot_school.id,
        email="test-verve-admin@verve-pilot.co.uk",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.VERVE_ADMIN,
        full_name="Test Verve Admin",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def instructor_token(client, instructor_user) -> str:
    response = client.post(
        "/v1/auth/login",
        json={"email": instructor_user.email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def other_school(db_session) -> DrivingSchool:
    school = DrivingSchool(name="Other School", pilot_code="OTHER-001")
    db_session.add(school)
    db_session.flush()
    return school


@pytest.fixture
def other_instructor(db_session, other_school) -> User:
    user = User(
        driving_school_id=other_school.id,
        email="other-instructor@other-school.co.uk",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.INSTRUCTOR,
        full_name="Other Instructor",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def other_learner(db_session, other_school, other_instructor) -> LearnerProfile:
    learner = LearnerProfile(
        driving_school_id=other_school.id,
        instructor_id=other_instructor.id,
        full_name="Other Learner",
        consent_status=ConsentStatus.GRANTED,
    )
    db_session.add(learner)
    db_session.flush()
    return learner


@pytest.fixture
def granted_learner(db_session, pilot_school, instructor_user) -> LearnerProfile:
    learner = LearnerProfile(
        driving_school_id=pilot_school.id,
        instructor_id=instructor_user.id,
        full_name="Alex Taylor",
        consent_status=ConsentStatus.GRANTED,
    )
    db_session.add(learner)
    db_session.flush()
    return learner


@pytest.fixture
def pending_learner(db_session, pilot_school, instructor_user) -> LearnerProfile:
    learner = LearnerProfile(
        driving_school_id=pilot_school.id,
        instructor_id=instructor_user.id,
        full_name="Sam Patel",
        consent_status=ConsentStatus.PENDING,
    )
    db_session.add(learner)
    db_session.flush()
    return learner


@pytest.fixture
def pilot_vehicle(db_session, pilot_school) -> Vehicle:
    vehicle = Vehicle(
        driving_school_id=pilot_school.id,
        registration="AB12 CDE",
        car_id="CAR-03",
        dashcam_ssid="DASH-CAR03",
        is_active=True,
    )
    db_session.add(vehicle)
    db_session.flush()
    return vehicle


@pytest.fixture
def other_vehicle(db_session, other_school) -> Vehicle:
    vehicle = Vehicle(
        driving_school_id=other_school.id,
        registration="XY99 ZZZ",
        is_active=True,
    )
    db_session.add(vehicle)
    db_session.flush()
    return vehicle


@pytest.fixture
def school_admin_token(client, school_admin_user) -> str:
    response = client.post(
        "/v1/auth/login",
        json={"email": school_admin_user.email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def verve_admin_token(client, verve_admin_user) -> str:
    response = client.post(
        "/v1/auth/login",
        json={"email": verve_admin_user.email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def rbac_client():
    """Minimal app to exercise RBAC dependencies in isolation."""
    rbac_app = FastAPI()

    @rbac_app.get("/instructor-only")
    def instructor_only(user=Depends(require_instructor)):
        return {"role": enum_value(user.role)}

    @rbac_app.get("/admin-only")
    def admin_only(user=Depends(require_admin)):
        return {"role": enum_value(user.role)}

    @rbac_app.get("/verve-admin-only")
    def verve_admin_only(user=Depends(require_verve_admin)):
        return {"role": enum_value(user.role)}

    rbac_app.dependency_overrides.clear()
    return rbac_app
