from fastapi.testclient import TestClient

from app.api.deps import get_current_user


def test_require_instructor_allows_instructor(rbac_client, instructor_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: instructor_user
    client = TestClient(rbac_client)
    response = client.get("/instructor-only")
    assert response.status_code == 200
    assert response.json()["role"] == "instructor"
    rbac_client.dependency_overrides.clear()


def test_require_instructor_rejects_school_admin(rbac_client, school_admin_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: school_admin_user
    client = TestClient(rbac_client)
    response = client.get("/instructor-only")
    assert response.status_code == 403
    assert response.json()["detail"]["error"]["code"] == "FORBIDDEN"
    rbac_client.dependency_overrides.clear()


def test_require_admin_allows_school_admin(rbac_client, school_admin_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: school_admin_user
    client = TestClient(rbac_client)
    response = client.get("/admin-only")
    assert response.status_code == 200
    rbac_client.dependency_overrides.clear()


def test_require_admin_allows_verve_admin(rbac_client, verve_admin_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: verve_admin_user
    client = TestClient(rbac_client)
    response = client.get("/admin-only")
    assert response.status_code == 200
    rbac_client.dependency_overrides.clear()


def test_require_verve_admin_rejects_school_admin(rbac_client, school_admin_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: school_admin_user
    client = TestClient(rbac_client)
    response = client.get("/verve-admin-only")
    assert response.status_code == 403
    rbac_client.dependency_overrides.clear()


def test_require_verve_admin_allows_verve_admin(rbac_client, verve_admin_user) -> None:
    rbac_client.dependency_overrides[get_current_user] = lambda: verve_admin_user
    client = TestClient(rbac_client)
    response = client.get("/verve-admin-only")
    assert response.status_code == 200
    rbac_client.dependency_overrides.clear()
