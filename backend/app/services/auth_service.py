
import uuid


from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.models import User, RefreshToken
from app.core.security import (
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
)
from app.config import REFRESH_TOKEN_EXPIRE_DAYS


class AuthenticationError(Exception):
    pass


def authenticate_user(
    db: Session,
    email: str,
    password: str,
):
    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(
            User.email == normalized_email
        )
    )

    if not user:
        raise AuthenticationError("Invalid email or password")

    if not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid email or password")

    if not user.is_active:
        raise AuthenticationError("Account is inactive")

    if user.role != "SUPER_ADMIN":
        raise AuthenticationError("Unauthorized role")

    return user


def create_login_tokens(
    db: Session,
    user: User,
):
    now = datetime.now(timezone.utc)

    access_token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )

    refresh_token = generate_refresh_token()

    refresh_record = RefreshToken(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=uuid.uuid4(),
        expires_at=now + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )

    db.add(refresh_record)
    db.commit()

    return access_token, refresh_token


def rotate_refresh_token(
    db: Session,
    raw_token: str,
):
    now = datetime.now(timezone.utc)
    token_hash = hash_refresh_token(raw_token)

    record = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )

    if not record:
        raise AuthenticationError("Invalid refresh token")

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

        raise AuthenticationError("Refresh token reuse detected")

    if record.expires_at <= now:
        raise AuthenticationError("Refresh token expired")

    user = db.get(User, record.user_id)

    if not user or not user.is_active or user.role != "SUPER_ADMIN":
        raise AuthenticationError("User is inactive or unauthorized")

    new_raw_token = generate_refresh_token()

    new_record = RefreshToken(
        id=uuid.uuid4(),
        user_id=user.id,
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

    access_token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )

    db.commit()

    return access_token, new_raw_token


def revoke_refresh_token(
    db: Session,
    raw_token: str,
):
    now = datetime.now(timezone.utc)

    record = db.scalar(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_refresh_token(raw_token)
        )
        .with_for_update()
    )

    if not record:
        return

    if record.revoked_at is None:
        record.revoked_at = now
        db.commit()


def revoke_all_user_refresh_tokens(
    db: Session,
    user_id: uuid.UUID,
):
    now = datetime.now(timezone.utc)

    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    db.commit()
