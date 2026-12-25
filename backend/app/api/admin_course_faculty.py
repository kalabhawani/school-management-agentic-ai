
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import Course, User
from app.schemas.course_faculty_assignment import (
    CourseFacultyAssignmentCreate,
    CourseFacultyAssignmentResponse,
)
from app.services import course_faculty_assignment_service

router = APIRouter(
    prefix="/api/admin/courses",
    tags=["Admin Course Faculty"],
)


@router.post(
    "/{course_id}/faculty",
    response_model=CourseFacultyAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_faculty(
    course_id: UUID,
    data: CourseFacultyAssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        assignment = (
            course_faculty_assignment_service.assign_faculty_to_course(
                db=db,
                course_id=course_id,
                faculty_id=data.faculty_id,
                assigned_by=current_user.id,
            )
        )

        faculty = db.get(User, data.faculty_id)

        return {
            "id": assignment.id,
            "course_id": assignment.course_id,
            "faculty_id": assignment.faculty_id,
            "faculty_email": faculty.email,
            "assigned_by": assignment.assigned_by,
            "created_at": assignment.created_at,
        }

    except ValueError as error:
        message = str(error)
        code = (
            status.HTTP_404_NOT_FOUND
            if message in ("Course not found", "Active faculty account not found")
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(
            status_code=code,
            detail=message,
        ) from error


@router.get(
    "/{course_id}/faculty",
    response_model=list[CourseFacultyAssignmentResponse],
)
def list_assigned_faculty(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if db.get(Course, course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    assignments = (
        course_faculty_assignment_service
        .get_course_faculty_assignments(db, course_id)
    )

    return [
        {
            "id": assignment.id,
            "course_id": assignment.course_id,
            "faculty_id": assignment.faculty_id,
            "faculty_email": email,
            "assigned_by": assignment.assigned_by,
            "created_at": assignment.created_at,
        }
        for assignment, email in assignments
    ]


@router.delete(
    "/{course_id}/faculty/{faculty_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def unassign_faculty(
    course_id: UUID,
    faculty_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if db.get(Course, course_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    removed = (
        course_faculty_assignment_service.remove_faculty_from_course(
            db=db,
            course_id=course_id,
            faculty_id=faculty_id,
        )
    )

    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Faculty assignment not found",
        )

    return None
