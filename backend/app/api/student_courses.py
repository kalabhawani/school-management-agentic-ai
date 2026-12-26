from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.config import COURSE_MATERIAL_STORAGE_DIR
from app.core.student_security import get_current_student
from app.database.connection import get_db
from app.database.models import (
    BatchPurchase,
    BatchPurchaseStatus,
    Course,
    CourseBatch,
    CourseBatchStatus,
    CourseMaterial,
    CourseMaterialStatus,
    Student,
)
from app.schemas.course import CourseResponse
from app.schemas.course_material import StudentCourseMaterialResponse
from app.schemas.student_courses import StudentEnrollmentResponse
from app.services import course_service, student_course_service
from app.services.student_course_service import AlreadyEnrolledError

router = APIRouter(
    prefix="/api/student/courses",
    tags=["Student Courses"],
)
materials_router = APIRouter(
    prefix="/api/student/materials",
    tags=["Student Course Materials"],
)


def _accessible_material_query(db: Session, student_id: UUID):
    return (
        db.query(CourseMaterial, CourseBatch.name)
        .join(CourseBatch, CourseBatch.id == CourseMaterial.batch_id)
        .join(Course, Course.id == CourseMaterial.course_id)
        .outerjoin(
            BatchPurchase,
            and_(
                BatchPurchase.batch_id == CourseBatch.id,
                BatchPurchase.student_id == student_id,
                BatchPurchase.status == BatchPurchaseStatus.CONFIRMED,
            ),
        )
        .filter(
            Course.status == "PUBLISHED",
            CourseBatch.status == CourseBatchStatus.APPROVED,
            CourseMaterial.status == CourseMaterialStatus.APPROVED,
            or_(
                CourseBatch.price == 0,
                BatchPurchase.id.is_not(None),
            ),
        )
    )


def _student_material_response(
    material: CourseMaterial,
    batch_name: str,
) -> StudentCourseMaterialResponse:
    if material.batch_id is None:
        raise ValueError("Student course materials must belong to a batch")

    return StudentCourseMaterialResponse(
        id=material.id,
        course_id=material.course_id,
        batch_id=material.batch_id,
        batch_name=batch_name,
        title=material.title,
        description=material.description,
        content_type=material.content_type,
        file_size=material.file_size,
        created_at=material.created_at,
        content_url=f"/api/student/materials/{material.id}/content",
    )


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
    return course_service.get_published_courses(
        db=db,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{course_id}/materials",
    response_model=list[StudentCourseMaterialResponse],
)
def list_student_course_materials(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    course = course_service.get_published_course(
        db=db,
        course_id=course_id,
    )
    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    rows = (
        _accessible_material_query(db, current_student.id)
        .filter(CourseMaterial.course_id == course_id)
        .order_by(CourseBatch.created_at.asc(), CourseMaterial.created_at.asc())
        .all()
    )
    return [
        _student_material_response(material, batch_name)
        for material, batch_name in rows
    ]


@router.get(
    "/{course_id}",
    response_model=CourseResponse,
    dependencies=[Depends(get_current_student)],
)
def get_student_course(
    course_id: UUID,
    db: Session = Depends(get_db),
) -> Course:
    course = course_service.get_published_course(
        db=db,
        course_id=course_id,
    )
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


@materials_router.get(
    "/{material_id}",
    response_model=StudentCourseMaterialResponse,
)
def get_student_material(
    material_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    row = (
        _accessible_material_query(db, current_student.id)
        .filter(CourseMaterial.id == material_id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course material not found or access is not available",
        )
    material, batch_name = row
    return _student_material_response(material, batch_name)


@materials_router.get("/{material_id}/content")
def stream_student_material(
    material_id: UUID,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    row = (
        _accessible_material_query(db, current_student.id)
        .filter(CourseMaterial.id == material_id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course material not found or access is not available",
        )

    material, _batch_name = row
    storage_root = COURSE_MATERIAL_STORAGE_DIR.resolve()
    file_path = (storage_root / material.storage_key).resolve()

    if storage_root not in file_path.parents or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course material file is unavailable",
        )

    if material.content_type not in {"application/pdf", "video/mp4"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported course material type",
        )

    safe_filename = Path(material.original_filename).name.replace('"', "")
    return FileResponse(
        path=file_path,
        media_type=material.content_type,
        headers={
            "Content-Disposition": f'inline; filename="{safe_filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
