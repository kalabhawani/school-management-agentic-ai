import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.config import (
    DATABASE_HOST,
    DATABASE_PASSWORD,
    DATABASE_PORT,
    DATABASE_USER,
    REFRESH_TOKEN_EXPIRE_DAYS,
)
from app.core import security
from app.core.security import hash_password, hash_refresh_token
from app.database.connection import Base
from app.database.models import RefreshToken, User
from app.services.auth_service import (
    AuthenticationError,
    authenticate_user,
    create_login_tokens,
    revoke_all_user_refresh_tokens,
    revoke_refresh_token,
    rotate_refresh_token,
)

TEST_DATABASE_NAME = "school_management_test"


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

    # Create tables only in the dedicated test database.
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
        "test-secret-key-for-unit-tests-32bytes",
    )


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


def create_test_refresh_token(
    db,
    user,
    family_id=None,
    expires_at=None,
    revoked_at=None,
):
    raw_token = security.generate_refresh_token()

    record = RefreshToken(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=hash_refresh_token(raw_token),
        family_id=family_id or uuid.uuid4(),
        expires_at=(
            expires_at
            or datetime.now(UTC)
            + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        ),
        revoked_at=revoked_at,
    )

    db.add(record)
    db.flush()

    return raw_token, record


# --------------------------------------------------
# authenticate_user
# --------------------------------------------------


def test_authenticate_user_success(db):
    user = create_test_user(db)

    result = authenticate_user(
        db,
        "admin@example.com",
        "StrongPassword123!",
    )

    assert result.id == user.id
    assert result.email == "admin@example.com"


def test_authenticate_user_normalizes_email(db):
    user = create_test_user(db)

    result = authenticate_user(
        db,
        "  ADMIN@EXAMPLE.COM  ",
        "StrongPassword123!",
    )

    assert result.id == user.id


def test_authenticate_user_rejects_unknown_email(db):
    with pytest.raises(
        AuthenticationError,
        match="Invalid email or password",
    ):
        authenticate_user(
            db,
            "unknown@example.com",
            "StrongPassword123!",
        )


def test_authenticate_user_rejects_wrong_password(db):
    create_test_user(db)

    with pytest.raises(
        AuthenticationError,
        match="Invalid email or password",
    ):
        authenticate_user(
            db,
            "admin@example.com",
            "WrongPassword123!",
        )


def test_authenticate_user_rejects_inactive_account(db):
    create_test_user(db, is_active=False)

    with pytest.raises(
        AuthenticationError,
        match="Account is inactive",
    ):
        authenticate_user(
            db,
            "admin@example.com",
            "StrongPassword123!",
        )


def test_authenticate_user_rejects_unauthorized_role(db):
    create_test_user(db, role="ADMIN")

    with pytest.raises(
        AuthenticationError,
        match="Unauthorized role",
    ):
        authenticate_user(
            db,
            "admin@example.com",
            "StrongPassword123!",
        )


# --------------------------------------------------
# create_login_tokens
# --------------------------------------------------


def test_create_login_tokens_persists_refresh_token(db):
    user = create_test_user(db)

    access_token, refresh_token = create_login_tokens(
        db,
        user,
    )

    assert access_token
    assert refresh_token
    assert refresh_token != hash_refresh_token(refresh_token)

    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    assert record is not None
    assert record.user_id == user.id
    assert record.revoked_at is None
    assert record.family_id is not None


def test_create_login_tokens_sets_expiration(db):
    user = create_test_user(db)

    _, refresh_token = create_login_tokens(
        db,
        user,
    )

    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    expected_expiry = (
        datetime.now(UTC)
        + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )

    assert record.expires_at > datetime.now(UTC)
    assert abs(
        (record.expires_at - expected_expiry).total_seconds()
    ) < 5


# --------------------------------------------------
# rotate_refresh_token
# --------------------------------------------------


def test_rotate_refresh_token_success(db):
    user = create_test_user(db)

    _, old_token = create_login_tokens(db, user)

    old_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(old_token)
        )
    )

    new_access_token, new_token = rotate_refresh_token(
        db,
        old_token,
    )

    assert new_access_token
    assert new_token
    assert new_token != old_token

    db.expire_all()

    updated_old_record = db.get(
        RefreshToken,
        old_record.id,
    )

    new_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(new_token)
        )
    )

    assert updated_old_record.revoked_at is not None
    assert updated_old_record.replaced_by == new_record.id
    assert new_record is not None
    assert new_record.user_id == user.id
    assert new_record.family_id == old_record.family_id
    assert new_record.revoked_at is None


def test_rotate_refresh_token_rejects_invalid_token(db):
    with pytest.raises(
        AuthenticationError,
        match="Invalid refresh token",
    ):
        rotate_refresh_token(
            db,
            "invalid-refresh-token",
        )


def test_rotate_refresh_token_rejects_expired_token(db):
    user = create_test_user(db)

    expired_token, _ = create_test_refresh_token(
        db,
        user,
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )

    with pytest.raises(
        AuthenticationError,
        match="Refresh token expired",
    ):
        rotate_refresh_token(db, expired_token)


def test_rotate_refresh_token_detects_reuse(db):
    user = create_test_user(db)

    _, original_token = create_login_tokens(db, user)

    _, replacement_token = rotate_refresh_token(
        db,
        original_token,
    )

    with pytest.raises(
        AuthenticationError,
        match="Refresh token reuse detected",
    ):
        rotate_refresh_token(db, original_token)

    db.expire_all()

    replacement_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(replacement_token)
        )
    )

    assert replacement_record.revoked_at is not None


def test_rotate_refresh_token_rejects_inactive_user(db):
    user = create_test_user(db)

    _, refresh_token = create_login_tokens(db, user)

    user.is_active = False
    db.flush()

    with pytest.raises(
        AuthenticationError,
        match="User is inactive or unauthorized",
    ):
        rotate_refresh_token(db, refresh_token)


def test_rotate_refresh_token_rejects_unauthorized_role(db):
    user = create_test_user(db)

    _, refresh_token = create_login_tokens(db, user)

    user.role = "ADMIN"
    db.flush()

    with pytest.raises(
        AuthenticationError,
        match="User is inactive or unauthorized",
    ):
        rotate_refresh_token(db, refresh_token)


# --------------------------------------------------
# revoke_refresh_token
# --------------------------------------------------


def test_revoke_refresh_token_success(db):
    user = create_test_user(db)

    _, refresh_token = create_login_tokens(db, user)

    revoke_refresh_token(db, refresh_token)

    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    assert record.revoked_at is not None


def test_revoke_refresh_token_unknown_token(db):
    # An unknown token should not raise an exception.
    revoke_refresh_token(
        db,
        "unknown-refresh-token",
    )


def test_revoke_refresh_token_does_not_revoke_twice(db):
    user = create_test_user(db)

    _, refresh_token = create_login_tokens(db, user)

    revoke_refresh_token(db, refresh_token)

    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    original_revoked_at = record.revoked_at

    revoke_refresh_token(db, refresh_token)

    db.expire_all()

    updated_record = db.get(
        RefreshToken,
        record.id,
    )

    assert updated_record.revoked_at == original_revoked_at


# --------------------------------------------------
# revoke_all_user_refresh_tokens
# --------------------------------------------------


def test_revoke_all_user_refresh_tokens(db):
    user = create_test_user(db)

    create_login_tokens(db, user)
    create_login_tokens(db, user)

    revoke_all_user_refresh_tokens(db, user.id)

    records = db.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id
        )
    ).all()

    assert len(records) == 2
    assert all(record.revoked_at is not None for record in records)


def test_revoke_all_user_refresh_tokens_does_not_affect_other_users(
    db,
):
    first_user = create_test_user(
        db,
        email="first@example.com",
    )

    second_user = create_test_user(
        db,
        email="second@example.com",
    )

    _, first_token = create_login_tokens(db, first_user)
    _, second_token = create_login_tokens(db, second_user)

    revoke_all_user_refresh_tokens(db, first_user.id)

    first_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(first_token)
        )
    )

    second_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(second_token)
        )
    )

    assert first_record.revoked_at is not None
    assert second_record.revoked_at is None