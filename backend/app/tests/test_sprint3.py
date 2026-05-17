"""Sprint 3: learners, consent, vehicles, sessions."""

from datetime import UTC, datetime

def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_instructor_lists_own_learners(
    client, instructor_token, granted_learner, pending_learner, other_learner
) -> None:
    response = client.get("/v1/learners", headers=_auth(instructor_token))
    assert response.status_code == 200
    data = response.json()
    ids = {item["id"] for item in data["items"]}
    assert str(granted_learner.id) in ids
    assert str(pending_learner.id) in ids
    assert str(other_learner.id) not in ids


def test_instructor_cannot_access_other_school_learner(
    client, instructor_token, other_learner
) -> None:
    response = client.get(f"/v1/learners/{other_learner.id}", headers=_auth(instructor_token))
    assert response.status_code == 404


def test_school_admin_lists_school_learners(
    client, school_admin_token, granted_learner, other_learner
) -> None:
    response = client.get("/v1/learners", headers=_auth(school_admin_token))
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert str(granted_learner.id) in ids
    assert str(other_learner.id) not in ids


def test_verve_admin_lists_all_learners(
    client, verve_admin_token, granted_learner, other_learner
) -> None:
    response = client.get("/v1/learners", headers=_auth(verve_admin_token))
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert str(granted_learner.id) in ids
    assert str(other_learner.id) in ids


def test_create_learner(client, instructor_token) -> None:
    response = client.post(
        "/v1/learners",
        headers=_auth(instructor_token),
        json={"full_name": "New Learner", "email": None, "phone": None},
    )
    assert response.status_code == 201
    assert response.json()["full_name"] == "New Learner"
    assert response.json()["consent_status"] == "pending"


def test_update_learner(client, instructor_token, granted_learner) -> None:
    response = client.patch(
        f"/v1/learners/{granted_learner.id}",
        headers=_auth(instructor_token),
        json={"full_name": "Alex T. Updated"},
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Alex T. Updated"


def test_create_consent_record(client, instructor_token, pending_learner) -> None:
    response = client.post(
        f"/v1/learners/{pending_learner.id}/consent",
        headers=_auth(instructor_token),
        json={"status": "granted", "method": "in_app", "notes": None},
    )
    assert response.status_code == 200
    assert response.json()["consent_status"] == "granted"


def test_get_consent_history(client, instructor_token, granted_learner) -> None:
    client.post(
        f"/v1/learners/{granted_learner.id}/consent",
        headers=_auth(instructor_token),
        json={"status": "granted", "method": "in_app"},
    )
    response = client.get(
        f"/v1/learners/{granted_learner.id}/consent",
        headers=_auth(instructor_token),
    )
    assert response.status_code == 200
    assert response.json()["current_consent_status"] == "granted"
    assert len(response.json()["records"]) >= 1


def test_list_vehicles(client, instructor_token, pilot_vehicle) -> None:
    response = client.get("/v1/vehicles", headers=_auth(instructor_token))
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert str(pilot_vehicle.id) in ids


def test_get_vehicle(client, instructor_token, pilot_vehicle) -> None:
    response = client.get(f"/v1/vehicles/{pilot_vehicle.id}", headers=_auth(instructor_token))
    assert response.status_code == 200
    assert response.json()["registration"] == "AB12 CDE"


def test_create_session(client, instructor_token, granted_learner, pilot_vehicle) -> None:
    response = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(granted_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "recording"
    assert data["end_time"] is None


def test_get_session(client, instructor_token, granted_learner, pilot_vehicle) -> None:
    create = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(granted_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    session_id = create.json()["id"]
    response = client.get(f"/v1/sessions/{session_id}", headers=_auth(instructor_token))
    assert response.status_code == 200
    assert response.json()["learner"]["full_name"] == "Alex Taylor"


def test_end_session(client, instructor_token, granted_learner, pilot_vehicle) -> None:
    create = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(granted_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    session_id = create.json()["id"]
    end_time = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    response = client.patch(
        f"/v1/sessions/{session_id}/end",
        headers=_auth(instructor_token),
        json={"end_time": end_time},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "uploading"
    assert response.json()["duration_seconds"] >= 0


def test_cannot_end_session_twice(
    client, instructor_token, granted_learner, pilot_vehicle
) -> None:
    create = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(granted_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    session_id = create.json()["id"]
    client.patch(f"/v1/sessions/{session_id}/end", headers=_auth(instructor_token), json={})
    response = client.patch(
        f"/v1/sessions/{session_id}/end",
        headers=_auth(instructor_token),
        json={},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["error"]["code"] == "INVALID_SESSION_STATE"


def test_cannot_create_session_without_consent(
    client, instructor_token, pending_learner, pilot_vehicle
) -> None:
    response = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(pending_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["error"]["code"] == "CONSENT_REQUIRED"


def test_cannot_create_session_across_schools(
    client, instructor_token, other_learner, pilot_vehicle
) -> None:
    response = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(other_learner.id), "vehicle_id": str(pilot_vehicle.id)},
    )
    assert response.status_code in (403, 404, 409)


def test_create_session_cross_school_vehicle_mismatch(
    client, instructor_token, granted_learner, other_vehicle
) -> None:
    response = client.post(
        "/v1/sessions",
        headers=_auth(instructor_token),
        json={"learner_id": str(granted_learner.id), "vehicle_id": str(other_vehicle.id)},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["error"]["code"] == "SCHOOL_MISMATCH"
