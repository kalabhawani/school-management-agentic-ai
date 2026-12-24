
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
from app.core.faculty_security import get_current_faculty
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import UserResponse
from app.schemas.faculty_auth import (
    FacultyLoginRequest,
    FacultyLoginResponse,
    FacultyRefreshResponse,
)
from app.services.faculty_auth_service import (
    FacultyAuthenticationError,
    authenticate_faculty,
    create_faculty_login_tokens,
    revoke_faculty_refresh_token,
    rotate_faculty_refresh_token,
)

router = APIRouter(
    prefix="/api/faculty/auth",
    tags=["Faculty Authentication"],
)

REFRESH_COOKIE_NAME = "faculty_refresh_token"
REFRESH_COOKIE_PATH = "/api/faculty/auth"


def set_faculty_refresh_cookie(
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


def clear_faculty_refresh_cookie(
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
    response_model=FacultyLoginResponse,
)
def faculty_login(
    data: FacultyLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> FacultyLoginResponse:
    try:
        faculty = authenticate_faculty(
            db=db,
            email=data.email,
            password=data.password,
        )
        access_token, refresh_token = (
            create_faculty_login_tokens(db, faculty)
        )

        set_faculty_refresh_cookie(response, refresh_token)

        return FacultyLoginResponse(
            access_token=access_token,
            faculty=UserResponse.model_validate(faculty),
        )

    except FacultyAuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


@router.post(
    "/refresh",
    response_model=FacultyRefreshResponse,
)
def faculty_refresh(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
) -> FacultyRefreshResponse | JSONResponse:
    if not refresh_token:
        clear_faculty_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faculty refresh token is missing",
        )

    try:
        access_token, new_refresh_token = (
            rotate_faculty_refresh_token(
                db=db,
                raw_token=refresh_token,
            )
        )

        set_faculty_refresh_cookie(response, new_refresh_token)

        return FacultyRefreshResponse(
            access_token=access_token,
        )

    except FacultyAuthenticationError as error:
        error_response = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(error)},
        )
        clear_faculty_refresh_cookie(error_response)
        return error_response


@router.post("/logout")
def faculty_logout(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
) -> dict[str, str]:
    if refresh_token:
        revoke_faculty_refresh_token(
            db=db,
            raw_token=refresh_token,
        )

    clear_faculty_refresh_cookie(response)

    return {"message": "Faculty logged out successfully"}


@router.get(
    "/me",
    response_model=UserResponse,
)
def faculty_me(
    current_faculty: User = Depends(get_current_faculty),
) -> User:
    return current_faculty
