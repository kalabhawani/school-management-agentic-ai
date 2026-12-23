
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.api import auth as auth_api
from app.config import (
    DATABASE_HOST,
    DATABASE_PASSWORD,
    DATABASE_PORT,
    DATABASE_USER,
    JWT_ALGORITHM,
)
from app.core import security
from app.core.security import hash_password, hash_refresh_token
from app.database.connection import Base, get_db
from app.database.models import RefreshToken, User
from app.main import app

TEST_DATABASE_NAME = "school_management_test"
TEST_JWT_SECRET = "test-secret-key-for-unit-tests-32bytes"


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

    Base.metadata.drop_all(engine)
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
        auth_api,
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


def create_test_user(
    db,
    email="admin@example.com",
    password="StrongPassword123!",
    role="SUPER_ADMIN",
    is_active=True,
):
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
    )

    db.add(user)
    db.flush()

    return user


def create_access_token(user):
    return security.create_access_token(
        user_id=str(user.id),
        role=user.role,
    )


def test_login_success_returns_access_token_and_user(client, db):
    user = create_test_user(db)

    response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["user"]["id"] == str(user.id)
    assert data["user"]["email"] == user.email
    assert data["user"]["role"] == "SUPER_ADMIN"
    assert data["user"]["is_active"] is True
    assert "password_hash" not in data["user"]


def test_login_sets_refresh_cookie(client, db):
    user = create_test_user(db)

    response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    cookie_header = response.headers.get("set-cookie", "").lower()

    assert "refresh_token=" in cookie_header
    assert "httponly" in cookie_header
    assert "path=/api/auth" in cookie_header
    assert "samesite=lax" in cookie_header


def test_login_with_invalid_password_returns_401(client, db):
    user = create_test_user(db)

    response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_unknown_email_returns_401(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_inactive_user_returns_401(client, db):
    user = create_test_user(
        db,
        is_active=False,
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_unauthorized_role_returns_401(client, db):
    user = create_test_user(
        db,
        role="ADMIN",
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_invalid_request_returns_422(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "not-an-email",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 422


def test_refresh_without_cookie_returns_401(client):
    response = client.post("/api/auth/refresh")

    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token is missing"


def test_refresh_with_invalid_token_returns_401_and_clears_cookie(client):
    client.cookies.set(
        "refresh_token",
        "invalid-refresh-token",
    )

    response = client.post("/api/auth/refresh")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid refresh token"

    cookie_header = response.headers.get("set-cookie", "").lower()

    assert "refresh_token=" in cookie_header
    assert "max-age=0" in cookie_header


def test_refresh_rotates_refresh_token(client, db):
    user = create_test_user(db)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200

    old_refresh_token = login_response.cookies["refresh_token"]

    refresh_response = client.post("/api/auth/refresh")

    assert refresh_response.status_code == 200

    data = refresh_response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"

    new_refresh_token = refresh_response.cookies["refresh_token"]

    assert new_refresh_token
    assert new_refresh_token != old_refresh_token

    old_token_hash = hash_refresh_token(old_refresh_token)

    old_token_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == old_token_hash
        )
    )

    assert old_token_record is not None
    assert old_token_record.revoked_at is not None


def test_logout_without_cookie_succeeds(client):
    response = client.post("/api/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"

    cookie_header = response.headers.get("set-cookie", "").lower()

    assert "refresh_token=" in cookie_header
    assert "max-age=0" in cookie_header


def test_logout_revokes_refresh_token(client, db):
    user = create_test_user(db)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": user.email,
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200

    refresh_token = login_response.cookies["refresh_token"]

    response = client.post("/api/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"

    token_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(
                refresh_token
            )
        )
    )

    assert token_record is not None
    assert token_record.revoked_at is not None


def test_me_without_access_token_returns_401(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_with_invalid_access_token_returns_401(client):
    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer invalid-token",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired access token"


def test_me_with_valid_access_token_returns_user(client, db):
    user = create_test_user(db)

    access_token = create_access_token(user)

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(user.id)
    assert data["email"] == user.email
    assert data["role"] == "SUPER_ADMIN"
    assert data["is_active"] is True
    assert "password_hash" not in data


def test_me_with_inactive_user_returns_401(client, db):
    user = create_test_user(db)

    access_token = create_access_token(user)

    user.is_active = False
    db.flush()

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "User is inactive or unauthorized"


def test_me_with_unauthorized_role_returns_401(client, db):
    user = create_test_user(
        db,
        role="ADMIN",
    )

    access_token = create_access_token(user)

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "User is inactive or unauthorized"


def test_me_with_refresh_token_as_bearer_returns_401(client, db):
    user = create_test_user(db)

    refresh_token_payload = {
        "sub": str(user.id),
        "role": user.role,
        "type": "refresh",
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }

    refresh_token = jwt.encode(
        refresh_token_payload,
        TEST_JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {refresh_token}",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid access token"
