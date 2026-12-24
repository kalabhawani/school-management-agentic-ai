
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.faculty_security import get_current_faculty
from app.database.connection import get_db
from app.database.models import User
from app.schemas.faculty_profile import (
    FacultyProfileCreate,
    FacultyProfileResponse,
    FacultyProfileUpdate,
)
from app.services import faculty_profile_service
from app.services.faculty_profile_service import FacultyProfileError

router = APIRouter(
    prefix="/api/faculty/profile",
    tags=["Faculty Profile"],
)


def handle_profile_error(error: FacultyProfileError) -> None:
    message = str(error)

    if message == "Faculty profile not found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        ) from error

    if message == "Faculty profile already exists":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from error

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=message,
    ) from error


@router.get(
    "",
    response_model=FacultyProfileResponse,
)
def get_my_profile(
    db: Session = Depends(get_db),
    current_faculty: User = Depends(get_current_faculty),
):
    try:
        return faculty_profile_service.get_faculty_profile(
            db=db,
            faculty=current_faculty,
        )
    except FacultyProfileError as error:
        handle_profile_error(error)


@router.post(
    "",
    response_model=FacultyProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_profile(
    data: FacultyProfileCreate,
    db: Session = Depends(get_db),
    current_faculty: User = Depends(get_current_faculty),
):
    try:
        return faculty_profile_service.create_faculty_profile(
            db=db,
            faculty=current_faculty,
            data=data,
        )
    except FacultyProfileError as error:
        handle_profile_error(error)


@router.put(
    "",
    response_model=FacultyProfileResponse,
)
def update_my_profile(
    data: FacultyProfileUpdate,
    db: Session = Depends(get_db),
    current_faculty: User = Depends(get_current_faculty),
):
    try:
        return faculty_profile_service.update_faculty_profile(
            db=db,
            faculty=current_faculty,
            data=data,
        )
    except FacultyProfileError as error:
        handle_profile_error(error)


@router.post(
    "/submit",
    response_model=FacultyProfileResponse,
)
def submit_my_profile(
    db: Session = Depends(get_db),
    current_faculty: User = Depends(get_current_faculty),
):
    try:
        return faculty_profile_service.submit_faculty_profile(
            db=db,
            faculty=current_faculty,
        )
    except FacultyProfileError as error:
        handle_profile_error(error)
