import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import REFRESH_TOKEN_EXPIRE_DAYS
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.database.models import Student, StudentRefreshToken


class StudentAuthenticationError(Exception):
    pass


def register_student(
    db: Session,
    full_name: str,
    email: str,
    password: str,
) -> Student:
    student = Student(
        full_name=full_name.strip(),
        email=email.strip().lower(),
        password_hash=hash_password(password),
    )

    db.add(student)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise StudentAuthenticationError(
            "Email is already registered"
        ) from None

    db.refresh(student)
    return student


def authenticate_student(
    db: Session,
    email: str,
    password: str,
) -> Student:
    student = db.scalar(
        select(Student).where(
            Student.email == email.strip().lower()
        )
    )

    if not student:
        raise StudentAuthenticationError(
            "Invalid email or password"
        )

    if not verify_password(password, student.password_hash):
        raise StudentAuthenticationError(
            "Invalid email or password"
        )

    if not student.is_active:
        raise StudentAuthenticationError(
            "Student account is inactive"
        )

    return student


def create_student_login_tokens(
    db: Session,
    student: Student,
) -> tuple[str, str]:
    now = datetime.now(UTC)

    access_token = create_access_token(
        user_id=str(student.id),
        role="STUDENT",
    )

    refresh_token = generate_refresh_token()

    record = StudentRefreshToken(
        id=uuid.uuid4(),
        student_id=student.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=uuid.uuid4(),
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(record)
    db.commit()

    return access_token, refresh_token


def rotate_student_refresh_token(
    db: Session,
    raw_token: str,
) -> tuple[str, str]:
    now = datetime.now(UTC)

    record = db.scalar(
        select(StudentRefreshToken)
        .where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(raw_token)
        )
        .with_for_update()
    )

    if not record:
        raise StudentAuthenticationError(
            "Invalid refresh token"
        )

    if record.revoked_at is not None:
        db.execute(
            update(StudentRefreshToken)
            .where(
                StudentRefreshToken.family_id == record.family_id,
                StudentRefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()

        raise StudentAuthenticationError(
            "Refresh token reuse detected"
        )

    if record.expires_at <= now:
        raise StudentAuthenticationError(
            "Refresh token expired"
        )

    student = db.get(Student, record.student_id)

    if not student or not student.is_active:
        raise StudentAuthenticationError(
            "Student account is inactive"
        )

    new_refresh_token = generate_refresh_token()

    new_record = StudentRefreshToken(
        id=uuid.uuid4(),
        student_id=student.id,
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
        user_id=str(student.id),
        role="STUDENT",
    )

    db.commit()

    return access_token, new_refresh_token


def revoke_student_refresh_token(
    db: Session,
    raw_token: str,
) -> None:
    record = db.scalar(
        select(StudentRefreshToken)
        .where(
            StudentRefreshToken.token_hash
            == hash_refresh_token(raw_token)
        )
        .with_for_update()
    )

    if record and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        db.commit()