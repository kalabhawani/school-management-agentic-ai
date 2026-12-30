from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import COURSE_MATERIAL_STORAGE_DIR
from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import (
    Course,
    CourseBatch,
    CourseMaterial,
    CourseMaterialStatus,
    User,
)
from app.schemas.course_material import (
    AdminCourseMaterialResponse,
    CourseMaterialResponse,
)

router = APIRouter(prefix="/api/admin/course-materials", tags=["Course Material Reviews"])


def _get_material(db: Session, material_id: UUID) -> CourseMaterial:
    material = db.query(CourseMaterial).filter(CourseMaterial.id == material_id).first()
    if material is None:
        raise HTTPException(status_code=404, detail="Course material not found")
    return material


@router.get("", response_model=list[AdminCourseMaterialResponse])
def list_course_materials(
    material_status: CourseMaterialStatus | None = None,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(CourseMaterial, User.email, Course.title, CourseBatch.name)
        .join(User, User.id == CourseMaterial.faculty_id)
        .join(Course, Course.id == CourseMaterial.course_id)
        .outerjoin(CourseBatch, CourseBatch.id == CourseMaterial.batch_id)
    )
    if material_status is not None:
        rows = rows.filter(CourseMaterial.status == material_status)

    return [
        AdminCourseMaterialResponse(
            **CourseMaterialResponse.model_validate(material).model_dump(),
            faculty_email=faculty_email,
            exam_title=exam_title,
            course_name=course_name,
        )
        for material, faculty_email, exam_title, course_name
        in rows.order_by(CourseMaterial.created_at.asc()).all()
    ]


@router.get("/{material_id}/content")
def preview_course_material(
    material_id: UUID,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    material = _get_material(db, material_id)
    root = COURSE_MATERIAL_STORAGE_DIR.resolve()
    path = (root / material.storage_key).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Material file is unavailable")
    return FileResponse(
        path,
        media_type=material.content_type,
        filename=material.original_filename,
        content_disposition_type="inline",
    )




@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_material(
    material_id: UUID,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    material = _get_material(db, material_id)
    root = COURSE_MATERIAL_STORAGE_DIR.resolve()
    path = (root / material.storage_key).resolve()

    if root not in path.parents:
        raise HTTPException(status_code=400, detail="Invalid material storage path")

    # Move the file aside first so a failed DB transaction can restore it.
    quarantine_path = path.with_name(f".{path.name}.{material.id}.deleting")
    moved_file = False
    try:
        if path.exists():
            path.replace(quarantine_path)
            moved_file = True
        db.delete(material)
        db.commit()
    except Exception:
        db.rollback()
        if moved_file and quarantine_path.exists():
            quarantine_path.replace(path)
        raise

    if moved_file:
        try:
            quarantine_path.unlink(missing_ok=True)
        except OSError as error:
            # The row is gone; report cleanup failure rather than silently claiming success.
            raise HTTPException(
                status_code=500,
                detail="Material was removed from the catalogue, but temporary file cleanup failed",
            ) from error
