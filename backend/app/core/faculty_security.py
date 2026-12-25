
import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.orm import Session

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.database.connection import get_db
from app.database.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_faculty(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired faculty access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not credentials:
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["exp", "iat", "sub"],
            },
        )

        if (
            payload.get("type") != "access"
            or payload.get("role") != "FACULTY"
        ):
            raise unauthorized

        faculty_id = uuid.UUID(payload["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ):
        raise unauthorized from None

    faculty = db.get(User, faculty_id)

    if (
        not faculty
        or not faculty.is_active
        or faculty.role != "FACULTY"
    ):
        raise unauthorized

    return faculty

def get_approved_faculty(
    faculty: User = Depends(get_current_faculty),
    db: Session = Depends(get_db),
) -> User:
    from app.database.models import FacultyProfile

    profile = (
        db.query(FacultyProfile)
        .filter(FacultyProfile.user_id == faculty.id)
        .first()
    )

    profile_status = (
        getattr(profile.status, "value", profile.status)
        if profile is not None
        else None
    )

    if profile_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your faculty profile must be approved "
            "before managing batches",
        )

    return faculty
