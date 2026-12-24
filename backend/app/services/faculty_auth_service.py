
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import REFRESH_TOKEN_EXPIRE_DAYS
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)
from app.database.models import RefreshToken, User


class FacultyAuthenticationError(Exception):
    pass


def authenticate_faculty(
    db: Session,
    email: str,
    password: str,
) -> User:
    faculty = db.scalar(
        select(User).where(
            User.email == email.strip().lower()
        )
    )

    if (
        not faculty
        or not verify_password(password, faculty.password_hash)
        or faculty.role != "FACULTY"
    ):
        raise FacultyAuthenticationError(
            "Invalid email or password"
        )

    if not faculty.is_active:
        raise FacultyAuthenticationError(
            "Faculty account is inactive"
        )

    return faculty


def create_faculty_login_tokens(
    db: Session,
    faculty: User,
) -> tuple[str, str]:
    if faculty.role != "FACULTY" or not faculty.is_active:
        raise FacultyAuthenticationError(
            "Faculty account is inactive or unauthorized"
        )

    now = datetime.now(UTC)
    access_token = create_access_token(
        user_id=str(faculty.id),
        role="FACULTY",
    )
    refresh_token = generate_refresh_token()

    record = RefreshToken(
        id=uuid.uuid4(),
        user_id=faculty.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=uuid.uuid4(),
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(record)
    db.commit()

    return access_token, refresh_token


def rotate_faculty_refresh_token(
    db: Session,
    raw_token: str,
) -> tuple[str, str]:
    now = datetime.now(UTC)
    record = db.scalar(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash
            == hash_refresh_token(raw_token)
        )
        .with_for_update()
    )

    if not record:
        raise FacultyAuthenticationError(
            "Invalid refresh token"
        )

    if record.revoked_at is not None:
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == record.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        raise FacultyAuthenticationError(
            "Refresh token reuse detected"
        )

    if record.expires_at <= now:
        raise FacultyAuthenticationError(
            "Refresh token expired"
        )

    faculty = db.get(User, record.user_id)

    if (
        not faculty
        or not faculty.is_active
        or faculty.role != "FACULTY"
    ):
        raise FacultyAuthenticationError(
            "Faculty account is inactive or unauthorized"
        )

    new_refresh_token = generate_refresh_token()
    new_record = RefreshToken(
        id=uuid.uuid4(),
        user_id=faculty.id,
        token_hash=hash_refresh_token(new_refresh_token),
        family_id=record.family_id,
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(new_record)
    db.flush()

    record.revoked_at = now
    record.replaced_by = new_record.id

    access_token = create_access_token(
        user_id=str(faculty.id),
        role="FACULTY",
    )

    db.commit()

    return access_token, new_refresh_token


def revoke_faculty_refresh_token(
    db: Session,
    raw_token: str,
) -> None:
    record = db.scalar(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash
            == hash_refresh_token(raw_token)
        )
        .with_for_update()
    )

    if record and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        db.commit()
