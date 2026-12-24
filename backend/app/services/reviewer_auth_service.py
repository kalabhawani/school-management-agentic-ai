
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
    REFRESH_TOKEN_EXPIRE_DAYS,
)
from app.core.security import (
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)
from app.database.models import RefreshToken, User

REVIEWER_ROLES = {"ADMIN", "SUPER_ADMIN"}


class ReviewerAuthenticationError(Exception):
    pass


def authenticate_reviewer(
    db: Session,
    email: str,
    password: str,
) -> User:
    normalized_email = email.strip().lower()

    reviewer = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if (
        not reviewer
        or not verify_password(password, reviewer.password_hash)
        or reviewer.role not in REVIEWER_ROLES
        or not reviewer.is_active
    ):
        raise ReviewerAuthenticationError(
            "Invalid email or password"
        )

    return reviewer


def create_reviewer_login_tokens(
    db: Session,
    reviewer: User,
) -> tuple[str, str]:
    if (
        reviewer.role not in REVIEWER_ROLES
        or not reviewer.is_active
    ):
        raise ReviewerAuthenticationError(
            "Reviewer account is inactive or unauthorized"
        )

    now = datetime.now(UTC)

    access_token = create_reviewer_access_token(reviewer)

    refresh_token = generate_refresh_token()

    record = RefreshToken(
        id=uuid.uuid4(),
        user_id=reviewer.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=uuid.uuid4(),
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(record)
    db.commit()

    return access_token, refresh_token


def rotate_reviewer_refresh_token(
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
        raise ReviewerAuthenticationError(
            "Invalid refresh token"
        )

    reviewer = db.get(User, record.user_id)

    if (
        not reviewer
        or not reviewer.is_active
        or reviewer.role not in REVIEWER_ROLES
    ):
        raise ReviewerAuthenticationError(
            "Reviewer account is inactive or unauthorized"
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

        raise ReviewerAuthenticationError(
            "Refresh token reuse detected"
        )

    if record.expires_at <= now:
        raise ReviewerAuthenticationError(
            "Refresh token expired"
        )

    new_raw_token = generate_refresh_token()

    new_record = RefreshToken(
        id=uuid.uuid4(),
        user_id=reviewer.id,
        token_hash=hash_refresh_token(new_raw_token),
        family_id=record.family_id,
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(new_record)
    db.flush()

    record.revoked_at = now
    record.replaced_by = new_record.id

    access_token = create_reviewer_access_token(reviewer)

    db.commit()

    return access_token, new_raw_token


def revoke_reviewer_refresh_token(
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

    if not record:
        return

    reviewer = db.get(User, record.user_id)

    if not reviewer or reviewer.role not in REVIEWER_ROLES:
        return

    if record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        db.commit()


def create_reviewer_access_token(
    reviewer: User,
) -> str:
    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    now = datetime.now(UTC)

    payload = {
        "sub": str(reviewer.id),
        "role": reviewer.role,
        "type": "access",
        "auth_context": "reviewer",
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
