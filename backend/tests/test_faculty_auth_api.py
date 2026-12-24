
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core import faculty_security, security
from app.core.security import hash_password
from app.database.connection import get_db
from app.database.models import User
from app.main import app

TEST_JWT_SECRET = "test-secret-key-for-unit-tests-32bytes"


@pytest.fixture(autouse=True)
def test_jwt_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )
    monkeypatch.setattr(
        faculty_security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)


def create_faculty(
    db_session,
    role="FACULTY",
    is_active=True,
):
    faculty = User(
        id=uuid.uuid4(),
        email="faculty@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role=role,
        is_active=is_active,
    )
    db_session.add(faculty)
    db_session.flush()
    return faculty


def test_faculty_login_success(client, db_session):
    faculty = create_faculty(db_session)

    response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": faculty.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["faculty"]["id"] == str(faculty.id)
    assert data["faculty"]["role"] == "FACULTY"
    assert "password_hash" not in data["faculty"]

    cookie = response.headers.get("set-cookie", "").lower()
    assert "faculty_refresh_token=" in cookie
    assert "httponly" in cookie
    assert "path=/api/faculty/auth" in cookie


def test_faculty_login_rejects_super_admin(client, db_session):
    create_faculty(db_session, role="SUPER_ADMIN")

    response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": "faculty@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_faculty_login_rejects_inactive_account(
    client,
    db_session,
):
    create_faculty(db_session, is_active=False)

    response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": "faculty@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_faculty_me_requires_authentication(client):
    response = client.get("/api/faculty/auth/me")

    assert response.status_code == 401


def test_faculty_me_returns_faculty(client, db_session):
    faculty = create_faculty(db_session)

    token = security.create_access_token(
        user_id=str(faculty.id),
        role="FACULTY",
    )

    response = client.get(
        "/api/faculty/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(faculty.id)
    assert response.json()["role"] == "FACULTY"


def test_faculty_me_rejects_admin_token(client, db_session):
    admin = create_faculty(
        db_session,
        role="SUPER_ADMIN",
    )

    token = security.create_access_token(
        user_id=str(admin.id),
        role="SUPER_ADMIN",
    )

    response = client.get(
        "/api/faculty/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_faculty_refresh_rotates_token(client, db_session):
    create_faculty(db_session)

    login_response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": "faculty@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200
    old_token = login_response.cookies["faculty_refresh_token"]

    refresh_response = client.post("/api/faculty/auth/refresh")

    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]

    new_token = refresh_response.cookies["faculty_refresh_token"]
    assert new_token
    assert new_token != old_token


def test_faculty_logout_clears_cookie(client):
    response = client.post("/api/faculty/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Faculty logged out successfully"
    )

    cookie = response.headers.get("set-cookie", "").lower()
    assert "faculty_refresh_token=" in cookie
    assert "max-age=0" in cookie
