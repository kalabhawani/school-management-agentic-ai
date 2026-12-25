from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.faculty_security import get_approved_faculty
from app.database.connection import get_db
from app.database.models import User
from app.schemas.course_batch import (
    CourseBatchCreate,
    CourseBatchResponse,
    CourseBatchUpdate,
)
from app.services import course_batch_service

router = APIRouter(
    prefix="/api/faculty/batches",
    tags=["Faculty Batches"],
)


def _handle_service_error(error: ValueError):
    message = str(error)

    if message == "Batch not found" or message == "Course not found":
        code = status.HTTP_404_NOT_FOUND
    elif message == "You are not assigned to this course":
        code = status.HTTP_403_FORBIDDEN
    else:
        code = status.HTTP_400_BAD_REQUEST

    raise HTTPException(
        status_code=code,
        detail=message,
    ) from error


@router.post(
    "",
    response_model=CourseBatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_faculty_batch(
    data: CourseBatchCreate,
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    try:
        return course_batch_service.create_batch(
            db,
            faculty.id,
            data,
        )
    except ValueError as error:
        _handle_service_error(error)


@router.get(
    "",
    response_model=list[CourseBatchResponse],
)
def list_faculty_batches(
    course_id: UUID | None = Query(default=None),
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    return course_batch_service.list_faculty_batches(
        db,
        faculty.id,
        course_id,
    )


@router.get(
    "/{batch_id}",
    response_model=CourseBatchResponse,
)
def get_faculty_batch(
    batch_id: UUID,
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    try:
        return course_batch_service.get_faculty_batch(
            db,
            batch_id,
            faculty.id,
        )
    except ValueError as error:
        _handle_service_error(error)


@router.patch(
    "/{batch_id}",
    response_model=CourseBatchResponse,
)
def update_faculty_batch(
    batch_id: UUID,
    data: CourseBatchUpdate,
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    try:
        return course_batch_service.update_batch(
            db,
            batch_id,
            faculty.id,
            data.model_dump(exclude_unset=True),
        )
    except ValueError as error:
        _handle_service_error(error)


@router.post(
    "/{batch_id}/submit",
    response_model=CourseBatchResponse,
)
def submit_faculty_batch(
    batch_id: UUID,
    faculty: User = Depends(get_approved_faculty),
    db: Session = Depends(get_db),
):
    try:
        return course_batch_service.submit_batch(
            db,
            batch_id,
            faculty.id,
        )
    except ValueError as error:
        _handle_service_error(error)