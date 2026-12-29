from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.core.student_security import get_current_student
from app.database.connection import get_db
from app.database.models import Course, CourseBatch, CourseBatchStatus, Student
from app.schemas.course import CourseResponse
from app.schemas.student_course_catalog import (
    StudentCourseCatalogItem,
    StudentCourseDetail,
    StudentCoursePurchaseResponse,
    StudentDemoMaterial,
)
from app.schemas.student_courses import StudentEnrollmentResponse
from app.services import course_service, student_course_service
from app.services.student_course_service import AlreadyEnrolledError

router = APIRouter(prefix="/api/student/courses", tags=["Student Courses"])


@router.get("/catalog/version")
def get_student_catalog_version(
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return a lightweight version for the published Exam/Course catalogue."""
    exam_count, exam_updated_at = db.query(
        func.count(Course.id), func.max(Course.updated_at)
    ).filter(Course.status == "PUBLISHED").one()

    course_count, course_updated_at = db.query(
        func.count(CourseBatch.id), func.max(CourseBatch.updated_at)
    ).join(Course, Course.id == CourseBatch.course_id).filter(
        Course.status == "PUBLISHED",
        CourseBatch.status == CourseBatchStatus.APPROVED,
        CourseBatch.student_visible.is_(True),
    ).one()

    version_parts = (
        str(exam_count),
        exam_updated_at.isoformat() if exam_updated_at else "",
        str(course_count),
        course_updated_at.isoformat() if course_updated_at else "",
    )
    return {"catalog_version": "|".join(version_parts)}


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


@router.get("", response_model=list[CourseResponse], dependencies=[Depends(get_current_student)])
def list_student_courses(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Course]:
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
    rows = student_course_service.list_student_accessible_courses(db=db, student_id=current_student.id)
    return _catalog_response(rows)


@router.get("/catalog/{course_id}/detail", response_model=StudentCourseDetail)
def get_catalog_course_detail(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    try:
        course, exam_title, exam_thumbnail_url, exam_banner_url, faculty_name = student_course_service.get_student_course_detail(db, course_id)
    except student_course_service.StudentCourseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return StudentCourseDetail(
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
        exam_thumbnail_url=exam_thumbnail_url,
        exam_banner_url=exam_banner_url,
        created_at=course.created_at,
    )


@router.post("/catalog/{course_id}/purchase", response_model=StudentCoursePurchaseResponse)
def purchase_catalog_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    try:
        purchase = student_course_service.purchase_student_course(db, current_student.id, course_id)
    except student_course_service.StudentCourseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return StudentCoursePurchaseResponse(
        id=purchase.id,
        batch_id=purchase.batch_id,
        amount_paid=purchase.amount_paid,
        currency=purchase.currency,
        status=purchase.status.value,
        confirmed_at=purchase.confirmed_at,
    )


@router.get("/catalog/{course_id}/materials", response_model=list[StudentDemoMaterial])
def list_catalog_course_demo_materials(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    try:
        materials = student_course_service.list_student_demo_materials(db, current_student.id, course_id)
    except student_course_service.StudentCourseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    result = []
    for item in materials:
        preview_token = jwt.encode(
            {
                "sub": str(current_student.id),
                "course_id": str(course_id),
                "material_id": str(item.id),
                "type": "student_demo_preview",
                "iat": datetime.now(UTC),
                "exp": datetime.now(UTC) + timedelta(hours=24),
            },
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        )
        result.append(
            StudentDemoMaterial(
                id=item.id,
                title=item.title,
                description=item.description,
                original_filename=item.original_filename,
                content_type=item.content_type,
                file_size=item.file_size,
                content_url=f"/api/student/courses/catalog/{course_id}/materials/{item.id}/content?preview_token={preview_token}",
            )
        )
    return result


@router.get("/catalog/{course_id}/materials/{material_id}/content")
def get_catalog_course_demo_material_content(
    course_id: UUID,
    material_id: UUID,
    preview_token: str = Query(...),
    db: Session = Depends(get_db),
):
    unauthorized = HTTPException(status_code=401, detail="Demo preview link is invalid or expired")
    try:
        payload = jwt.decode(
            preview_token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "iat", "sub"]},
        )
        if (
            payload.get("type") != "student_demo_preview"
            or payload.get("course_id") != str(course_id)
            or payload.get("material_id") != str(material_id)
        ):
            raise unauthorized
        student_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise unauthorized from None

    student = db.get(Student, student_id)
    if student is None or not student.is_active:
        raise unauthorized
    try:
        path, material = student_course_service.get_student_demo_material_path(
            db, student_id, course_id, material_id
        )
    except (student_course_service.StudentCourseNotFoundError, student_course_service.StudentMaterialNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(
        path,
        media_type=material.content_type,
        filename=material.original_filename,
        content_disposition_type="inline",
    )


@router.get("/{course_id}", response_model=CourseResponse, dependencies=[Depends(get_current_student)])
def get_student_course(course_id: UUID, db: Session = Depends(get_db)) -> Course:
    course = course_service.get_published_course(db=db, course_id=course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.post("/{course_id}/enroll", response_model=StudentEnrollmentResponse, status_code=status.HTTP_201_CREATED)
def enroll_in_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
) -> StudentEnrollmentResponse:
    try:
        return student_course_service.enroll_student(db=db, student_id=current_student.id, course_id=course_id)
    except student_course_service.CourseNotAvailableError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AlreadyEnrolledError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
