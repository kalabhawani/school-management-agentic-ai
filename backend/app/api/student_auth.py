
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.config import COOKIE_SECURE, REFRESH_TOKEN_EXPIRE_DAYS
from app.core.student_security import get_current_student
from app.database.connection import get_db
from app.database.models import Student
from app.schemas.student_auth import (
    StudentLoginRequest,
    StudentLoginResponse,
    StudentRefreshResponse,
    StudentRegisterRequest,
    StudentResponse,
)
from app.services.student_auth_service import (
    StudentAuthenticationError,
    authenticate_student,
    create_student_login_tokens,
    register_student,
    revoke_student_refresh_token,
    rotate_student_refresh_token,
)

router = APIRouter(
    prefix="/api/student/auth",
    tags=["Student Authentication"],
)

REFRESH_COOKIE_NAME = "student_refresh_token"
REFRESH_COOKIE_PATH = "/api/student/auth"


def set_student_refresh_cookie(
    response: Response,
    refresh_token: str,
) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=REFRESH_COOKIE_PATH,
    )


def clear_student_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )


@router.post(
    "/register",
    response_model=StudentLoginResponse,
    status_code=status.HTTP_201_CREATED,
)
def student_register(
    data: StudentRegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        student = register_student(
            db=db,
            full_name=data.full_name,
            email=str(data.email),
            password=data.password,
        )

        access_token, refresh_token = create_student_login_tokens(
            db=db,
            student=student,
        )

        set_student_refresh_cookie(response, refresh_token)

        return StudentLoginResponse(
            access_token=access_token,
            student=student,
        )

    except StudentAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/login",
    response_model=StudentLoginResponse,
)
def student_login(
    data: StudentLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        student = authenticate_student(
            db=db,
            email=str(data.email),
            password=data.password,
        )

        access_token, refresh_token = create_student_login_tokens(
            db=db,
            student=student,
        )

        set_student_refresh_cookie(response, refresh_token)

        return StudentLoginResponse(
            access_token=access_token,
            student=student,
        )

    except StudentAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc



@router.post(
    "/refresh",
    response_model=StudentRefreshResponse,
)
def student_refresh(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if not refresh_token:
        clear_student_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Student refresh token is missing",
        )

    try:
        access_token, new_refresh_token = rotate_student_refresh_token(
            db=db,
            raw_token=refresh_token,
        )

        set_student_refresh_cookie(response, new_refresh_token)

        return StudentRefreshResponse(
            access_token=access_token,
        )

    except StudentAuthenticationError:
        error_response = Response(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content='{"detail":"Invalid refresh token"}',
            media_type="application/json",
        )

        clear_student_refresh_cookie(error_response)

        return error_response



@router.post("/logout")
def student_logout(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if refresh_token:
        revoke_student_refresh_token(
            db=db,
            raw_token=refresh_token,
        )

    clear_student_refresh_cookie(response)

    return {"message": "Student logged out successfully"}


@router.get(
    "/me",
    response_model=StudentResponse,
)
def student_me(
    current_student: Student = Depends(get_current_student),
):
    return current_student