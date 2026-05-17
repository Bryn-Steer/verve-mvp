def test_login_success(client, instructor_user) -> None:
    response = client.post(
        "/v1/auth/login",
        json={"email": instructor_user.email, "password": "testpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert "access_token" in data
    assert data["expires_in"] > 0
    assert data["user"]["email"] == instructor_user.email
    assert data["user"]["role"] == "instructor"
    assert data["user"]["full_name"] == "Test Instructor"


def test_login_failed_wrong_password(client, instructor_user) -> None:
    response = client.post(
        "/v1/auth/login",
        json={"email": instructor_user.email, "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["detail"]["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_failed_unknown_email(client) -> None:
    response = client.post(
        "/v1/auth/login",
        json={"email": "nobody@pilot-school.co.uk", "password": "testpass123"},
    )
    assert response.status_code == 401
    assert response.json()["detail"]["error"]["code"] == "INVALID_CREDENTIALS"


def test_me_with_valid_token(client, instructor_user, instructor_token, pilot_school) -> None:
    response = client.get(
        "/v1/me",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == instructor_user.email
    assert data["role"] == "instructor"
    assert data["driving_school_id"] == str(pilot_school.id)
    assert data["driving_school_name"] == "Test Driving School"


def test_me_without_token(client) -> None:
    response = client.get("/v1/me")
    assert response.status_code == 401
    assert response.json()["detail"]["error"]["code"] == "NOT_AUTHENTICATED"


def test_me_with_invalid_token(client) -> None:
    response = client.get(
        "/v1/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert response.status_code == 401
