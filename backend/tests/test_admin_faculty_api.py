import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_current_user
from app.core.security import verify_password
from app.database.connection import get_db
from app.database.models import User
from app.main import app


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def authorized_client(client, db_session):
    admin = User(
        id=uuid.uuid4(),
        email="admin@example.com",
        password_hash="test-password-hash",
        role="SUPER_ADMIN",
        is_active=True,
    )

    db_session.add(admin)
    db_session.flush()

    app.dependency_overrides[get_current_user] = lambda: admin

    return client, db_session


def test_create_faculty_success(authorized_client):
    client, db_session = authorized_client

    response = client.post(
        "/api/admin/faculty",
        json={
            "email": "faculty@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "faculty@example.com"
    assert data["role"] == "FACULTY"
    assert data["is_active"] is True
    assert "password_hash" not in data

    faculty = (
        db_session.query(User)
        .filter_by(email="faculty@example.com")
        .one()
    )

    assert faculty.role == "FACULTY"
    assert verify_password(
        "StrongPassword123!",
        faculty.password_hash,
    )


def test_create_faculty_normalizes_email(authorized_client):
    client, db_session = authorized_client

    response = client.post(
        "/api/admin/faculty",
        json={
            "email": "  Faculty@Example.com  ",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "faculty@example.com"

    faculty = (
        db_session.query(User)
        .filter_by(email="faculty@example.com")
        .one()
    )

    assert faculty.role == "FACULTY"


def test_create_faculty_rejects_duplicate_email(
    authorized_client,
):
    client, db_session = authorized_client

    existing = User(
        email="faculty@example.com",
        password_hash="existing-password-hash",
        role="FACULTY",
        is_active=True,
    )

    db_session.add(existing)
    db_session.flush()

    response = client.post(
        "/api/admin/faculty",
        json={
            "email": "FACULTY@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 409


def test_create_faculty_requires_authentication(client):
    response = client.post(
        "/api/admin/faculty",
        json={
            "email": "faculty@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "faculty@example.com",
            "password": "short",
        },
        {
            "email": "faculty@example.com",
        },
        {
            "password": "StrongPassword123!",
        },
    ],
)
def test_create_faculty_rejects_invalid_payload(
    authorized_client,
    payload,
):
    client, _ = authorized_client

    response = client.post(
        "/api/admin/faculty",
        json=payload,
    )

    assert response.status_code == 422