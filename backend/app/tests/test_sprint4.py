"""Sprint 4: presigned upload flow and processing queue."""

from unittest.mock import MagicMock

import pytest

from app.services import queue_service, storage_service

from .conftest import TEST_PASSWORD


@pytest.fixture
def mock_aws(monkeypatch):
    enqueued: list[dict] = []

    def fake_presign(*, storage_key: str, content_type: str, expires_in: int | None = None) -> str:
        return f"http://localhost:9000/verve-uploads/{storage_key}?signed=1"

    def fake_enqueue(session_id, media_file_id=None):
        enqueued.append(
            {
                "session_id": str(session_id),
                "media_file_id": str(media_file_id) if media_file_id else None,
            }
        )
        return "test-sqs-message-id"

    monkeypatch.setattr(storage_service, "generate_presigned_put_url", fake_presign)
    monkeypatch.setattr(queue_service, "enqueue_processing_job", fake_enqueue)
    storage_service.get_s3_client.cache_clear()
    queue_service.get_sqs_client.cache_clear()
    return enqueued


@pytest.fixture
def uploading_session_id(client, instructor_token, granted_learner, pilot_vehicle) -> str:
    create = client.post(
        "/v1/sessions",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={
            "learner_id": str(granted_learner.id),
            "vehicle_id": str(pilot_vehicle.id),
        },
    )
    assert create.status_code == 201
    session_id = create.json()["id"]
    end = client.patch(
        f"/v1/sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={},
    )
    assert end.status_code == 200
    assert end.json()["status"] == "uploading"
    return session_id


def _init_payload(file_type: str = "road_video") -> dict:
    return {
        "files": [
            {
                "file_type": file_type,
                "content_type": "video/mp4",
                "byte_size": 1024,
            }
        ]
    }


def _all_files_init_payload() -> dict:
    return {
        "files": [
            {"file_type": "road_video", "content_type": "video/mp4", "byte_size": 100},
            {"file_type": "cabin_video", "content_type": "video/mp4", "byte_size": 100},
            {"file_type": "telemetry_json", "content_type": "application/json", "byte_size": 50},
        ]
    }


def _all_files_complete_payload() -> dict:
    return {
        "files": [
            {"file_type": "road_video", "etag": '"road"'},
            {"file_type": "cabin_video", "etag": '"cabin"'},
            {"file_type": "telemetry_json", "etag": '"telemetry"'},
        ]
    }


def test_upload_init_happy_path(
    client, instructor_token, uploading_session_id, mock_aws
) -> None:
    response = client.post(
        f"/v1/sessions/{uploading_session_id}/upload-init",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_init_payload(),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == uploading_session_id
    assert len(data["uploads"]) == 1
    upload = data["uploads"][0]
    assert upload["file_type"] == "road_video"
    assert upload["media_file_id"]
    assert upload["s3_key"] == upload["storage_key"]
    assert "signed=1" in upload["upload_url"]
    assert upload["headers"]["Content-Type"] == "video/mp4"


def test_upload_init_rejects_unauthorised_school(
    client,
    db_session,
    other_instructor,
    uploading_session_id,
    mock_aws,
) -> None:
    login = client.post(
        "/v1/auth/login",
        json={"email": other_instructor.email, "password": TEST_PASSWORD},
    )
    other_token = login.json()["access_token"]
    response = client.post(
        f"/v1/sessions/{uploading_session_id}/upload-init",
        headers={"Authorization": f"Bearer {other_token}"},
        json=_init_payload(),
    )
    # Cross-school access is hidden as not found (same as learner/session GET).
    assert response.status_code == 404


def test_upload_init_rejects_invalid_session_state(
    client, instructor_token, granted_learner, pilot_vehicle, mock_aws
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
    response = client.post(
        f"/v1/sessions/{session_id}/upload-init",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_init_payload(),
    )
    assert response.status_code == 409
    assert response.json()["detail"]["error"]["code"] == "INVALID_SESSION_STATE"


def test_upload_complete_happy_path(
    client, instructor_token, uploading_session_id, mock_aws
) -> None:
    init = client.post(
        f"/v1/sessions/{uploading_session_id}/upload-init",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_init_payload(),
    )
    assert init.status_code == 200

    response = client.patch(
        f"/v1/sessions/{uploading_session_id}/upload-complete",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_complete_payload(),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "processing"
    assert data["upload_status"] == "complete"
    assert data["processing_status"] == "queued"
    assert len(mock_aws) == 1
    assert mock_aws[0]["session_id"] == uploading_session_id


def test_upload_complete_rejects_unknown_file_type(
    client, instructor_token, uploading_session_id, mock_aws
) -> None:
    response = client.patch(
        f"/v1/sessions/{uploading_session_id}/upload-complete",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json={"files": [{"file_type": "road_video", "etag": '"x"'}]},
    )
    assert response.status_code == 404


def test_upload_complete_enqueues_job(
    client, instructor_token, uploading_session_id, mock_aws, monkeypatch
) -> None:
    mock_enqueue = MagicMock(return_value="msg-123")
    monkeypatch.setattr(queue_service, "enqueue_processing_job", mock_enqueue)

    client.post(
        f"/v1/sessions/{uploading_session_id}/upload-init",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_init_payload(),
    )
    client.patch(
        f"/v1/sessions/{uploading_session_id}/upload-complete",
        headers={"Authorization": f"Bearer {instructor_token}"},
        json=_all_files_complete_payload(),
    )

    mock_enqueue.assert_called_once()
    session_arg, media_arg = mock_enqueue.call_args[0]
    assert str(session_arg) == uploading_session_id
    assert media_arg is not None
