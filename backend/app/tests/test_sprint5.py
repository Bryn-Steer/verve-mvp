"""Sprint 5: analysis jobs, worker processing, GET /analysis."""

from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models import AnalysisJob, Session
from app.models.enums import AnalysisJobStatus, ProcessingStatus, SessionStatus
from app.services.analysis_processor import JobProcessingError, process_session_job

from .conftest import TEST_PASSWORD
from .test_sprint4 import _all_files_complete_payload, _all_files_init_payload, mock_aws


@pytest.fixture
def uploaded_session_id(client, instructor_token, granted_learner, pilot_vehicle, mock_aws):
    create = client.post(
        "/v1/sessions",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={
            "learner_id": str(granted_learner.id),
            "vehicle_id": str(pilot_vehicle.id),
        },
    )
    session_id = create.json()["id"]
    client.patch(
        f"/v1/sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={},
    )
    client.post(
        f"/v1/sessions/{session_id}/upload-init",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_init_payload(),
    )
    complete = client.patch(
        f"/v1/sessions/{session_id}/upload-complete",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_complete_payload(),
    )
    assert complete.status_code == 200
    return session_id


def test_worker_processes_job_creates_analysis(db_session, uploaded_session_id) -> None:
    session_id = UUID(uploaded_session_id)
    job = process_session_job(db_session, session_id=session_id)
    db_session.commit()

    assert job.status == AnalysisJobStatus.COMPLETED
    assert job.result is not None
    assert job.result["overall_score"] == 72
    assert len(job.result["coaching_points"]) == 3
    assert job.result["processing_version"]

    session = db_session.scalar(
        select(Session).where(Session.id == session_id).options(joinedload(Session.summary))
    )
    assert session is not None
    assert session.status == SessionStatus.COMPLETE
    assert session.processing_status == ProcessingStatus.COMPLETE
    assert session.summary is not None


def test_failed_job_marked_failed(db_session, uploaded_session_id) -> None:
    session_id = UUID(uploaded_session_id)
    with pytest.raises(JobProcessingError):
        process_session_job(db_session, session_id=session_id, force_fail=True)
    db_session.commit()

    job = db_session.scalar(select(AnalysisJob).where(AnalysisJob.session_id == session_id))
    assert job is not None
    assert job.status == AnalysisJobStatus.FAILED
    assert job.error_message

    session = db_session.get(Session, session_id)
    assert session.status == SessionStatus.FAILED


def test_get_analysis_completed(
    client, instructor_token, uploaded_session_id, db_session
) -> None:
    process_session_job(db_session, session_id=UUID(uploaded_session_id))
    db_session.commit()

    response = client.get(
        f"/v1/sessions/{uploaded_session_id}/analysis",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["analysis"]["overall_score"] == 72
    assert len(data["analysis"]["coaching_points"]) == 3


def test_get_analysis_processing_before_worker(
    client, instructor_token, uploaded_session_id
) -> None:
    response = client.get(
        f"/v1/sessions/{uploaded_session_id}/analysis",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "processing"


def test_get_analysis_pending_for_recording_session(
    client, instructor_token, granted_learner, pilot_vehicle
) -> None:
    create = client.post(
        "/v1/sessions",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={
            "learner_id": str(granted_learner.id),
            "vehicle_id": str(pilot_vehicle.id),
        },
    )
    session_id = create.json()["id"]
    response = client.get(
        f"/v1/sessions/{session_id}/analysis",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "pending"


def test_get_analysis_cross_school_404(
    client, other_instructor, uploaded_session_id, db_session
) -> None:
    login = client.post(
        "/v1/auth/login",
        json={"email": other_instructor.email, "password": TEST_PASSWORD},
    )
    token = login.json()["access_token"]
    response = client.get(
        f"/v1/sessions/{uploaded_session_id}/analysis",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404


def test_get_analysis_unknown_session_404(client, instructor_token) -> None:
    response = client.get(
        "/v1/sessions/00000000-0000-0000-0000-000000000099/analysis",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 404


def test_validate_job_payload_missing_session() -> None:
    from app.services.analysis_processor import validate_job_payload

    with pytest.raises(JobProcessingError):
        validate_job_payload({})
