
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Response,
    status,
)
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import COOKIE_SECURE, REFRESH_TOKEN_EXPIRE_DAYS
from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import UserResponse
from app.schemas.reviewer_auth import (
    ReviewerLoginRequest,
    ReviewerLoginResponse,
    ReviewerRefreshResponse,
)
from app.services.reviewer_auth_service import (
    ReviewerAuthenticationError,
    authenticate_reviewer,
    create_reviewer_login_tokens,
    revoke_reviewer_refresh_token,
    rotate_reviewer_refresh_token,
)

router = APIRouter(
    prefix="/api/reviewer/auth",
    tags=["Reviewer Authentication"],
)

REFRESH_COOKIE_NAME = "reviewer_refresh_token"
REFRESH_COOKIE_PATH = "/api/reviewer/auth"


def set_reviewer_refresh_cookie(
    response: Response,
    token: str,
) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path=REFRESH_COOKIE_PATH,
    )


def clear_reviewer_refresh_cookie(
    response: Response,
) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )


@router.post(
    "/login",
    response_model=ReviewerLoginResponse,
)
def reviewer_login(
    data: ReviewerLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> ReviewerLoginResponse:
    try:
        reviewer = authenticate_reviewer(
            db=db,
            email=data.email,
            password=data.password,
        )

        access_token, refresh_token = (
            create_reviewer_login_tokens(db, reviewer)
        )

        set_reviewer_refresh_cookie(response, refresh_token)

        return ReviewerLoginResponse(
            access_token=access_token,
            user=UserResponse.model_validate(reviewer),
        )

    except ReviewerAuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


@router.post(
    "/refresh",
    response_model=ReviewerRefreshResponse,
)
def reviewer_refresh(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
) -> ReviewerRefreshResponse | JSONResponse:
    if not refresh_token:
        clear_reviewer_refresh_cookie(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Reviewer refresh token is missing",
        )

    try:
        access_token, new_refresh_token = (
            rotate_reviewer_refresh_token(
                db=db,
                raw_token=refresh_token,
            )
        )

        set_reviewer_refresh_cookie(
            response,
            new_refresh_token,
        )

        return ReviewerRefreshResponse(
            access_token=access_token,
        )

    except ReviewerAuthenticationError as error:
        error_response = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(error)},
        )

        clear_reviewer_refresh_cookie(error_response)

        return error_response


@router.post("/logout")
def reviewer_logout(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
) -> dict[str, str]:
    if refresh_token:
        revoke_reviewer_refresh_token(
            db=db,
            raw_token=refresh_token,
        )

    clear_reviewer_refresh_cookie(response)

    return {
        "message": "Reviewer logged out successfully",
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
def reviewer_me(
    current_reviewer: User = Depends(get_current_reviewer),
) -> User:
    return current_reviewer
