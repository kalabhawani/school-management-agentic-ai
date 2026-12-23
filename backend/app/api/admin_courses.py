from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import Course, User
from app.schemas.course import (
    CourseCreate,
    CourseResponse,
    CourseUpdate,
)
from app.services import course_service

router = APIRouter(
    prefix="/api/admin/courses",
    tags=["Admin Courses"],
)


def get_existing_course(
    db: Session,
    course_id: UUID,
) -> Course:
    course = course_service.get_course(db, course_id)

    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    return course


@router.post(
    "",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_course(
    data: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    return course_service.create_course(
        db=db,
        data=data,
        created_by=current_user.id,
    )


@router.get(
    "",
    response_model=list[CourseResponse],
)
def list_courses(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Course]:
    return course_service.get_courses(
        db=db,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{course_id}",
    response_model=CourseResponse,
)
def get_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    return get_existing_course(db, course_id)


@router.patch(
    "/{course_id}",
    response_model=CourseResponse,
)
def update_course(
    course_id: UUID,
    data: CourseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    if not data.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided",
        )

    course = get_existing_course(db, course_id)

    try:
        return course_service.update_course(
            db=db,
            course=course,
            data=data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


@router.delete(
    "/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    course = get_existing_course(db, course_id)

    course_service.delete_course(db, course)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{course_id}/publish",
    response_model=CourseResponse,
)
def publish_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    course = get_existing_course(db, course_id)

    if course.status == "PUBLISHED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Course is already published",
        )

    return course_service.change_course_status(
        db=db,
        course=course,
        new_status="PUBLISHED",
    )


@router.patch(
    "/{course_id}/unpublish",
    response_model=CourseResponse,
)
def unpublish_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    course = get_existing_course(db, course_id)

    if course.status == "DRAFT":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Course is already a draft",
        )

    return course_service.change_course_status(
        db=db,
        course=course,
        new_status="DRAFT",
    )