
import uuid
from datetime import UTC, datetime, timedelta

import jwt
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
from app.core.security import hash_refresh_token
from app.database.connection import Base
from app.database.models import StudentRefreshToken
from app.services.student_auth_service import (
    StudentAuthenticationError,
    authenticate_student,
    create_student_login_tokens,
    register_student,
    revoke_student_refresh_token,
    rotate_student_refresh_token,
)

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


def create_test_student(
    db,
    email="student@example.com",
    password="StrongPassword123!",
    is_active=True,
):
    return register_student(
        db=db,
        full_name="Test Student",
        email=email,
        password=password,
    )


def create_test_refresh_token(
    db,
    student,
    family_id=None,
    expires_at=None,
    revoked_at=None,
):
    raw_token = security.generate_refresh_token()

    record = StudentRefreshToken(
        id=uuid.uuid4(),
        student_id=student.id,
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
# register_student
# --------------------------------------------------


def test_register_student_success(db):
    student = create_test_student(db)

    assert student.id is not None
    assert student.full_name == "Test Student"
    assert student.email == "student@example.com"
    assert student.is_active is True
    assert student.password_hash != "StrongPassword123!"
    assert security.verify_password(
        "StrongPassword123!",
        student.password_hash,
    )


def test_register_student_normalizes_email(db):
    student = register_student(
        db=db,
        full_name="Test Student",
        email="  STUDENT@EXAMPLE.COM  ",
        password="StrongPassword123!",
    )

    assert student.email == "student@example.com"


def test_register_student_strips_name(db):
    student = register_student(
        db=db,
        full_name="  Test Student  ",
        email="student@example.com",
        password="StrongPassword123!",
    )

    assert student.full_name == "Test Student"


def test_register_student_rejects_duplicate_email(db):
    create_test_student(db)

    with pytest.raises(
        StudentAuthenticationError,
        match="Email is already registered",
    ):
        create_test_student(
            db,
            email="STUDENT@example.com",
        )


# --------------------------------------------------
# authenticate_student
# --------------------------------------------------


def test_authenticate_student_success(db):
    student = create_test_student(db)

    result = authenticate_student(
        db=db,
        email="student@example.com",
        password="StrongPassword123!",
    )

    assert result.id == student.id


def test_authenticate_student_normalizes_email(db):
    student = create_test_student(db)

    result = authenticate_student(
        db=db,
        email="  STUDENT@EXAMPLE.COM  ",
        password="StrongPassword123!",
    )

    assert result.id == student.id


def test_authenticate_student_rejects_unknown_email(db):
    with pytest.raises(
        StudentAuthenticationError,
        match="Invalid email or password",
    ):
        authenticate_student(
            db=db,
            email="unknown@example.com",
            password="StrongPassword123!",
        )


def test_authenticate_student_rejects_wrong_password(db):
    create_test_student(db)

    with pytest.raises(
        StudentAuthenticationError,
        match="Invalid email or password",
    ):
        authenticate_student(
            db=db,
            email="student@example.com",
            password="WrongPassword123!",
        )


def test_authenticate_student_rejects_inactive_account(db):
    student = create_test_student(db)
    student.is_active = False
    db.flush()

    with pytest.raises(
        StudentAuthenticationError,
        match="Student account is inactive",
    ):
        authenticate_student(
            db=db,
            email="student@example.com",
            password="StrongPassword123!",
        )


# --------------------------------------------------
# create_student_login_tokens
# --------------------------------------------------


def test_create_student_login_tokens_persists_refresh_token(db):
    student = create_test_student(db)

    access_token, refresh_token = create_student_login_tokens(
        db=db,
        student=student,
    )

    assert access_token
    assert refresh_token
    assert refresh_token != hash_refresh_token(refresh_token)

    record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    assert record is not None
    assert record.student_id == student.id
    assert record.revoked_at is None
    assert record.family_id is not None


def test_create_student_login_tokens_sets_expiration(db):
    student = create_test_student(db)

    _, refresh_token = create_student_login_tokens(
        db=db,
        student=student,
    )

    record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(refresh_token)
        )
    )

    expected_expiry = (
        datetime.now(UTC)
        + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )

    assert record is not None
    assert record.expires_at > datetime.now(UTC)
    assert abs(
        (record.expires_at - expected_expiry).total_seconds()
    ) < 5


def test_create_student_login_tokens_uses_student_role(db):
    student = create_test_student(db)

    access_token, _ = create_student_login_tokens(
        db=db,
        student=student,
    )

    payload = jwt.decode(
        access_token,
        TEST_JWT_SECRET,
        algorithms=["HS256"],
    )

    assert payload["sub"] == str(student.id)
    assert payload["role"] == "STUDENT"
    assert payload["type"] == "access"


# --------------------------------------------------
# rotate_student_refresh_token
# --------------------------------------------------


def test_rotate_student_refresh_token_success(db):
    student = create_test_student(db)

    raw_token, old_record = create_test_refresh_token(
        db,
        student,
    )

    access_token, new_refresh_token = (
        rotate_student_refresh_token(
            db=db,
            raw_token=raw_token,
        )
    )

    assert access_token
    assert new_refresh_token
    assert new_refresh_token != raw_token

    db.refresh(old_record)

    assert old_record.revoked_at is not None
    assert old_record.replaced_by is not None

    new_record = db.scalar(
        select(StudentRefreshToken).where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(new_refresh_token)
        )
    )

    assert new_record is not None
    assert new_record.student_id == student.id
    assert new_record.family_id == old_record.family_id
    assert new_record.revoked_at is None
    assert new_record.id == old_record.replaced_by


def test_rotate_student_refresh_token_rejects_invalid_token(db):
    with pytest.raises(
        StudentAuthenticationError,
        match="Invalid refresh token",
    ):
        rotate_student_refresh_token(
            db=db,
            raw_token="invalid-refresh-token",
        )


def test_rotate_student_refresh_token_rejects_expired_token(db):
    student = create_test_student(db)

    raw_token, _ = create_test_refresh_token(
        db,
        student,
        expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )

    with pytest.raises(
        StudentAuthenticationError,
        match="Refresh token expired",
    ):
        rotate_student_refresh_token(
            db=db,
            raw_token=raw_token,
        )


def test_rotate_student_refresh_token_rejects_inactive_student(db):
    student = create_test_student(db)
    student.is_active = False
    db.flush()

    raw_token, _ = create_test_refresh_token(
        db,
        student,
    )

    with pytest.raises(
        StudentAuthenticationError,
        match="Student account is inactive",
    ):
        rotate_student_refresh_token(
            db=db,
            raw_token=raw_token,
        )


def test_rotate_student_refresh_token_detects_reuse(db):
    student = create_test_student(db)

    family_id = uuid.uuid4()

    raw_token, old_record = create_test_refresh_token(
        db,
        student,
        family_id=family_id,
        revoked_at=datetime.now(UTC),
    )

    _, active_record = create_test_refresh_token(
        db,
        student,
        family_id=family_id,
    )

    with pytest.raises(
        StudentAuthenticationError,
        match="Refresh token reuse detected",
    ):
        rotate_student_refresh_token(
            db=db,
            raw_token=raw_token,
        )

    db.refresh(active_record)

    assert active_record.revoked_at is not None
    assert old_record.revoked_at is not None


# --------------------------------------------------
# revoke_student_refresh_token
# --------------------------------------------------


def test_revoke_student_refresh_token_success(db):
    student = create_test_student(db)

    raw_token, record = create_test_refresh_token(
        db,
        student,
    )

    revoke_student_refresh_token(
        db=db,
        raw_token=raw_token,
    )

    db.refresh(record)

    assert record.revoked_at is not None


def test_revoke_student_refresh_token_ignores_invalid_token(db):
    revoke_student_refresh_token(
        db=db,
        raw_token="invalid-refresh-token",
    )


def test_revoke_student_refresh_token_does_not_revoke_twice(db):
    student = create_test_student(db)

    revoked_at = datetime.now(UTC) - timedelta(minutes=1)

    raw_token, record = create_test_refresh_token(
        db,
        student,
        revoked_at=revoked_at,
    )

    revoke_student_refresh_token(
        db=db,
        raw_token=raw_token,
    )

    db.refresh(record)

    assert record.revoked_at == revoked_at
