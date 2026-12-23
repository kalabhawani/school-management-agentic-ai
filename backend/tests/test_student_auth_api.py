
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.config import (
    DATABASE_HOST,
    DATABASE_PASSWORD,
    DATABASE_PORT,
    DATABASE_USER,
    JWT_ALGORITHM,
)
from app.core import security, student_security
from app.core.security import hash_password, hash_refresh_token
from app.database.connection import Base, get_db
from app.database.models import (
    Student,
    StudentRefreshToken,
    User,
)
from app.main import app

TEST_DATABASE_NAME = "school_management_test"
TEST_JWT_SECRET = "test-secret-key-for-unit-tests-32bytes"

STUDENT_REFRESH_COOKIE = "student_refresh_token"
STUDENT_REFRESH_COOKIE_PATH = "/api/student/auth"


@pytest.fixture(scope="session")
def test_engine():
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=DATABASE_USER,
        password=DATABASE_PASSWORD,
        host=DATABASE_HOST,
        port=int(DATABASE_PORT),
        database=TEST_DATABASE_NAME,
    )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    Base.metadata.create_all(engine)

    yield engine

    engine.dispose()


@pytest.fixture
def db(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def test_jwt_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )

    monkeypatch.setattr(
        student_security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)


def create_test_student(
    db,
    email="student@example.com",
    password="StrongPassword123!",
    is_active=True,
):
    student = Student(
        id=uuid.uuid4(),
        full_name="Test Student",
        email=email,
        password_hash=hash_password(password),
        is_active=is_active,
    )

    db.add(student)
    db.flush()

    return student


def create_test_admin(db):
    user = User(
        id=uuid.uuid4(),
        email="admin@example.com",
        password_hash=hash_password("AdminPassword123!"),
        role="SUPER_ADMIN",
        is_active=True,
    )

    db.add(user)
    db.flush()

    return user


def create_student_access_token(student):
    return security.create_access_token(
        user_id=str(student.id),
        role="STUDENT",
    )


def create_admin_access_token(admin):
    return security.create_access_token(
        user_id=str(admin.id),
        role=admin.role,
    )


def register_student(client):
    return client.post(
        "/api/student/auth/register",
        json={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "StrongPassword123!",
        },
    )


# --------------------------------------------------
# Registration
# --------------------------------------------------


def test_student_register_success(client, db):
    response = register_student(client)

    assert response.status_code == 201

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["student"]["email"] == "student@example.com"
    assert data["student"]["full_name"] == "Test Student"
    assert "password_hash" not in data["student"]

    student = db.scalar(
        select(Student).where(
            Student.email == "student@example.com"
        )
    )

    assert student is not None
    assert student.password_hash != "StrongPassword123!"


def test_student_register_sets_refresh_cookie(client):
    response = register_student(client)

    assert response.status_code == 201

    cookie_header = response.headers.get(
        "set-cookie",
        "",
    ).lower()

    assert "student_refresh_token=" in cookie_header
    assert "httponly" in cookie_header
    assert "path=/api/student/auth" in cookie_header
    assert "samesite=lax" in cookie_header


def test_student_register_rejects_duplicate_email(client):
    first_response = register_student(client)

    assert first_response.status_code == 201

    second_response = client.post(
        "/api/student/auth/register",
        json={
            "full_name": "Another Student",
            "email": "STUDENT@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert second_response.status_code == 409
    assert (
        second_response.json()["detail"]
        == "Email is already registered"
    )


def test_student_register_rejects_invalid_email(client):
    response = client.post(
        "/api/student/auth/register",
        json={
            "full_name": "Test Student",
            "email": "invalid-email",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 422


def test_student_register_rejects_short_password(client):
    response = client.post(
        "/api/student/auth/register",
        json={
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


# --------------------------------------------------
# Login
# --------------------------------------------------


def test_student_login_success(client, db):
    student = create_test_student(db)

    response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["student"]["id"] == str(student.id)
    assert data["student"]["email"] == student.email


def test_student_login_sets_separate_refresh_cookie(client, db):
    student = create_test_student(db)

    response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    cookie_header = response.headers.get(
        "set-cookie",
        "",
    ).lower()

    assert "student_refresh_token=" in cookie_header
    assert "path=/api/student/auth" in cookie_header
    assert not cookie_header.startswith("refresh_token=")


def test_student_login_rejects_wrong_password(client, db):
    student = create_test_student(db)

    response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_student_login_rejects_unknown_email(client):
    response = client.post(
        "/api/student/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_student_login_rejects_inactive_student(client, db):
    student = create_test_student(
        db,
        is_active=False,
    )

    response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# Current student profile
# --------------------------------------------------


def test_student_me_returns_authenticated_student(client, db):
    student = create_test_student(db)

    token = create_student_access_token(student)

    response = client.get(
        "/api/student/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(student.id)
    assert data["email"] == student.email
    assert data["full_name"] == student.full_name
    assert "password_hash" not in data


def test_student_me_rejects_missing_token(client):
    response = client.get("/api/student/auth/me")

    assert response.status_code == 401


def test_student_me_rejects_invalid_token(client):
    response = client.get(
        "/api/student/auth/me",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401


def test_student_me_rejects_admin_access_token(client, db):
    admin = create_test_admin(db)

    token = create_admin_access_token(admin)

    response = client.get(
        "/api/student/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_student_me_rejects_inactive_student(client, db):
    student = create_test_student(db)

    token = create_student_access_token(student)

    student.is_active = False
    db.flush()

    response = client.get(
        "/api/student/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_student_me_rejects_wrong_token_type(client, db):
    student = create_test_student(db)

    token = jwt.encode(
        {
            "sub": str(student.id),
            "role": "STUDENT",
            "type": "refresh",
        },
        TEST_JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/student/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# Refresh
# --------------------------------------------------


def test_student_refresh_without_cookie_returns_401(client):
    response = client.post("/api/student/auth/refresh")

    assert response.status_code == 401
    assert (
        response.json()["detail"]
        == "Student refresh token is missing"
    )


def test_student_refresh_rotates_token(client, db):
    student = create_test_student(db)

    login_response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    old_token = login_response.cookies[
        STUDENT_REFRESH_COOKIE
    ]

    old_record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(old_token)
        )
    )

    assert old_record is not None

    response = client.post(
        "/api/student/auth/refresh",
    )

    assert response.status_code == 200
    assert response.json()["access_token"]

    new_token = response.cookies[
        STUDENT_REFRESH_COOKIE
    ]

    assert new_token != old_token

    db.refresh(old_record)

    assert old_record.revoked_at is not None
    assert old_record.replaced_by is not None


def test_student_refresh_rejects_invalid_token_and_clears_cookie(client):
    client.cookies.set(
        STUDENT_REFRESH_COOKIE,
        "invalid-refresh-token",
        path=STUDENT_REFRESH_COOKIE_PATH,
    )

    response = client.post(
        "/api/student/auth/refresh",
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid refresh token"

    cookie_header = response.headers.get(
        "set-cookie",
        "",
    ).lower()

    assert "student_refresh_token=" in cookie_header
    assert "max-age=0" in cookie_header


def test_student_refresh_rejects_admin_refresh_token(client, db):
    admin = create_test_admin(db)

    from app.services.auth_service import create_login_tokens

    _, admin_refresh_token = create_login_tokens(
        db,
        admin,
    )

    client.cookies.set(
        STUDENT_REFRESH_COOKIE,
        admin_refresh_token,
        path=STUDENT_REFRESH_COOKIE_PATH,
    )

    response = client.post(
        "/api/student/auth/refresh",
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid refresh token"


# --------------------------------------------------
# Logout
# --------------------------------------------------


def test_student_logout_revokes_refresh_token(client, db):
    student = create_test_student(db)

    login_response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    refresh_token = login_response.cookies[
        STUDENT_REFRESH_COOKIE
    ]

    record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    assert record is not None
    assert record.revoked_at is None

    response = client.post(
        "/api/student/auth/logout",
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Student logged out successfully"
    }

    db.refresh(record)

    assert record.revoked_at is not None

    cookie_header = response.headers.get(
        "set-cookie",
        "",
    ).lower()

    assert "student_refresh_token=" in cookie_header
    assert "max-age=0" in cookie_header


def test_student_logout_without_cookie_succeeds(client):
    response = client.post(
        "/api/student/auth/logout",
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Student logged out successfully"
    }


# --------------------------------------------------
# Authentication isolation
# --------------------------------------------------


def test_student_refresh_does_not_consume_student_cookie_as_admin_cookie(
    client,
    db,
):
    student = create_test_student(db)

    login_response = client.post(
        "/api/student/auth/login",
        json={
            "email": student.email,
            "password": "StrongPassword123!",
        },
    )

    student_token = login_response.cookies[
        STUDENT_REFRESH_COOKIE
    ]

    response = client.post("/api/auth/refresh")

    assert response.status_code == 401

    record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(student_token)
        )
    )

    assert record is not None
    assert record.revoked_at is None
