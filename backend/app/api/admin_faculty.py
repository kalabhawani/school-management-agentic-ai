from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import User
from app.database.models.faculty_profile import FacultyProfileStatus
from app.schemas.admin_faculty import (
    FacultyCreate,
    FacultyCreateResponse,
    FacultyDirectoryItem,
    FacultyDirectoryResponse,
)
from app.schemas.admin_faculty_courses import AdminFacultyCourseItem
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
        
@router.get(
    "/directory",
    response_model=FacultyDirectoryResponse,
)
def get_faculty_directory(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FacultyDirectoryResponse:
    faculty_accounts = (
        admin_faculty_service.list_faculty_accounts(db)
    )

    counts = {
        "NOT_SUBMITTED": 0,
        "DRAFT": 0,
        "PENDING": 0,
        "APPROVED": 0,
        "CHANGES_REQUESTED": 0,
        "REJECTED": 0,
    }

    items = []

    for faculty in faculty_accounts:
        profile = faculty.faculty_profile

        if profile is None:
            profile_status = "NOT_SUBMITTED"
        else:
            profile_status = (
                profile.status.value
                if isinstance(profile.status, FacultyProfileStatus)
                else str(profile.status)
            )

        if profile_status in counts:
            counts[profile_status] += 1

        items.append(
            FacultyDirectoryItem(
                faculty_id=faculty.id,
                faculty_email=faculty.email,
                account_created_at=faculty.created_at,
                account_is_active=faculty.is_active,
                profile_status=profile_status,
                profile=profile,
            )
        )

    return FacultyDirectoryResponse(
        total_faculty=len(faculty_accounts),
        not_submitted=counts["NOT_SUBMITTED"],
        draft=counts["DRAFT"],
        pending=counts["PENDING"],
        approved=counts["APPROVED"],
        changes_requested=counts["CHANGES_REQUESTED"],
        rejected=counts["REJECTED"],
        items=items,
    )


@router.get(
    "/{faculty_id}/courses",
    response_model=list[AdminFacultyCourseItem],
)
def get_faculty_courses(
    faculty_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    faculty = db.get(User, faculty_id)
    if faculty is None or faculty.role != "FACULTY":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Faculty account not found",
        )

    rows = admin_faculty_service.list_faculty_courses(db, faculty_id)
    return [
        AdminFacultyCourseItem(
            id=course.id,
            exam_id=course.course_id,
            exam_title=exam_title,
            name=course.name,
            description=course.description,
            schedule=course.schedule,
            duration=course.duration,
            price=course.price,
            status=course.status,
            created_at=course.created_at,
            updated_at=course.updated_at,
            materials_count=materials_count,
        )
        for course, exam_title, materials_count in rows
    ]


@router.delete(
    "/{faculty_id}",
    response_model=FacultyCreateResponse,
)
def deactivate_faculty(
    faculty_id: __import__("uuid").UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return admin_faculty_service.deactivate_faculty(db, faculty_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
