from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.student_security import get_current_student
from app.database.connection import get_db
from app.database.models import Course, Student
from app.schemas.course import CourseResponse
from app.schemas.student_course_catalog import StudentCourseCatalogItem
from app.schemas.student_courses import StudentEnrollmentResponse
from app.services import course_service, student_course_service
from app.services.student_course_service import AlreadyEnrolledError

router = APIRouter(
    prefix="/api/student/courses",
    tags=["Student Courses"],
)


def _catalog_response(rows: list[tuple]) -> list[StudentCourseCatalogItem]:
    return [
        StudentCourseCatalogItem(
            id=course.id,
            exam_id=course.course_id,
            exam_title=exam_title,
            name=course.name,
            description=course.description,
            schedule=course.schedule,
            duration=course.duration,
            price=course.price,
            faculty_id=course.faculty_id,
            faculty_name=faculty_name,
        )
        for course, exam_title, faculty_name in rows
    ]


@router.get(
    "",
    response_model=list[CourseResponse],
    dependencies=[Depends(get_current_student)],
)
def list_student_courses(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Course]:
    # Existing endpoint remains the published Exam catalogue for Home.
    return course_service.get_published_courses(db=db, skip=skip, limit=limit)


@router.get("/catalog", response_model=list[StudentCourseCatalogItem])
def list_exam_course_catalog(
    exam_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    rows = student_course_service.list_exam_course_catalog(db=db, exam_id=exam_id)
    return _catalog_response(rows)


@router.get("/my-courses", response_model=list[StudentCourseCatalogItem])
def list_my_student_courses(
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    rows = student_course_service.list_student_accessible_courses(
        db=db,
        student_id=current_student.id,
    )
    return _catalog_response(rows)


@router.get(
    "/{course_id}",
    response_model=CourseResponse,
    dependencies=[Depends(get_current_student)],
)
def get_student_course(course_id: UUID, db: Session = Depends(get_db)) -> Course:
    course = course_service.get_published_course(db=db, course_id=course_id)
    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )
    return course


@router.post(
    "/{course_id}/enroll",
    response_model=StudentEnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def enroll_in_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
) -> StudentEnrollmentResponse:
    try:
        return student_course_service.enroll_student(
            db=db,
            student_id=current_student.id,
            course_id=course_id,
        )
    except student_course_service.CourseNotAvailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except AlreadyEnrolledError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
