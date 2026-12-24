from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import User
from app.schemas.admin_faculty import (
    FacultyCreate,
    FacultyCreateResponse,
)
from app.services import admin_faculty_service

router = APIRouter(
    prefix="/api/admin/faculty",
    tags=["Admin Faculty"],
)


@router.post(
    "",
    response_model=FacultyCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_faculty(
    data: FacultyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    try:
        return admin_faculty_service.create_faculty(
            db=db,
            data=data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from error