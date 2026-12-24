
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

REVIEWER_ROLES = {"ADMIN", "SUPER_ADMIN"}


def get_current_reviewer(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired reviewer access token",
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
                "require": [
                    "exp",
                    "iat",
                    "sub",
                    "role",
                    "type",
                    "auth_context",
                ],
            },
        )

        if (
            payload.get("type") != "access"
            or payload.get("role") not in REVIEWER_ROLES
            or payload.get("auth_context") != "reviewer"
        ):
            raise unauthorized

        user_id = uuid.UUID(payload["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ):
        raise unauthorized from None

    reviewer = db.get(User, user_id)

    if (
        not reviewer
        or not reviewer.is_active
        or reviewer.role not in REVIEWER_ROLES
        or reviewer.role != payload.get("role")
    ):
        raise unauthorized

    return reviewer
