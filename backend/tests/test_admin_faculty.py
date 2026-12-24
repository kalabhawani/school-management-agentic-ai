from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api import auth as admin_auth
from app.core.security import hash_password, verify_password
from app.database.connection import get_db
from app.database.models import User
from app.main import app


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        

def create_super_admin(db_session) -> User:
    admin = User(
        email="superadmin@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role="SUPER_ADMIN",
        is_active=True,
    )
    db_session.add(admin)
    db_session.flush()
    return admin


def create_existing_faculty(
    db_session,
    email="existing.faculty@example.com",
) -> User:
    faculty = User(
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        role="FACULTY",
        is_active=True,
    )
    db_session.add(faculty)
    db_session.flush()
    return faculty


def create_access_token_for_role(user: User) -> str:
    now = datetime.now(UTC)

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }

    return jwt.encode(
        payload,
        admin_auth.JWT_SECRET_KEY,
        algorithm=admin_auth.JWT_ALGORITHM,
    )


def create_reviewer_token(user: User) -> str:
    now = datetime.now(UTC)

    payload = {
        "sub": str(user.id),
        "role": "SUPER_ADMIN",
        "type": "access",
        "auth_context": "reviewer",
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }

    return jwt.encode(
        payload,
        admin_auth.JWT_SECRET_KEY,
        algorithm=admin_auth.JWT_ALGORITHM,
    )


def admin_headers(admin: User) -> dict[str, str]:
    token = create_access_token_for_role(admin)

    return {
        "Authorization": f"Bearer {token}",
    }


def test_super_admin_can_create_faculty(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)

    response = client.post(
        "/api/admin/faculty",
        headers=admin_headers(admin),
        json={
            "email": "faculty@example.com",
            "password": "FacultyPassword123!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "faculty@example.com"
    assert data["role"] == "FACULTY"
    assert data["is_active"] is True
    assert "password_hash" not in data


def test_faculty_email_is_normalized(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)

    response = client.post(
        "/api/admin/faculty",
        headers=admin_headers(admin),
        json={
            "email": "  Faculty.User@Example.COM  ",
            "password": "FacultyPassword123!",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "faculty.user@example.com"

    faculty = (
        db_session.query(User)
        .filter(
            User.email == "faculty.user@example.com"
        )
        .one()
    )

    assert faculty.email == "faculty.user@example.com"


def test_faculty_password_is_hashed(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)
    password = "FacultyPassword123!"

    response = client.post(
        "/api/admin/faculty",
        headers=admin_headers(admin),
        json={
            "email": "hash.faculty@example.com",
            "password": password,
        },
    )

    assert response.status_code == 201

    faculty = (
        db_session.query(User)
        .filter(
            User.email == "hash.faculty@example.com"
        )
        .one()
    )

    assert faculty.password_hash != password
    assert verify_password(
        password,
        faculty.password_hash,
    )

    assert password not in str(faculty.password_hash)
    assert password not in response.text


def test_duplicate_faculty_email_returns_409(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)
    headers = admin_headers(admin)

    payload = {
        "email": "duplicate@example.com",
        "password": "FacultyPassword123!",
    }

    first_response = client.post(
        "/api/admin/faculty",
        headers=headers,
        json=payload,
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/api/admin/faculty",
        headers=headers,
        json={
            "email": "  DUPLICATE@example.com  ",
            "password": "AnotherPassword123!",
        },
    )

    assert second_response.status_code == 409


def test_reviewer_token_is_rejected(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)

    token = create_reviewer_token(admin)

    response = client.post(
        "/api/admin/faculty",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "email": "reviewer.test@example.com",
            "password": "FacultyPassword123!",
        },
    )

    assert response.status_code == 401


def test_faculty_token_is_rejected(
    client: TestClient,
    db_session,
):
    create_super_admin(db_session)
    faculty = create_existing_faculty(db_session)

    login_response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": faculty.email,
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200

    faculty_token = login_response.json()["access_token"]

    response = client.post(
        "/api/admin/faculty",
        headers={
            "Authorization": f"Bearer {faculty_token}",
        },
        json={
            "email": "faculty.attack@example.com",
            "password": "FacultyPassword123!",
        },
    )

    assert response.status_code == 401


def test_unauthenticated_request_returns_401(
    client: TestClient,
):
    response = client.post(
        "/api/admin/faculty",
        json={
            "email": "unauthorized@example.com",
            "password": "FacultyPassword123!",
        },
    )

    assert response.status_code == 401


def test_created_faculty_can_login(
    client: TestClient,
    db_session,
):
    admin = create_super_admin(db_session)

    email = "new.faculty@example.com"
    password = "FacultyPassword123!"

    create_response = client.post(
        "/api/admin/faculty",
        headers=admin_headers(admin),
        json={
            "email": email,
            "password": password,
        },
    )

    assert create_response.status_code == 201

    login_response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200

    login_data = login_response.json()

    assert login_data["access_token"]
    assert login_data["token_type"] == "bearer"
    assert login_data["faculty"]["email"] == email
    assert login_data["faculty"]["role"] == "FACULTY"

    assert "password_hash" not in login_data["faculty"]

    assert "faculty_refresh_token" in login_response.cookies
