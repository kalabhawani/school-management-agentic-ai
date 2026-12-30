from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import COURSE_MATERIAL_STORAGE_DIR
from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import CourseMaterial, CourseMaterialStatus, User
from app.schemas.course_material import CourseMaterialResponse

router = APIRouter(prefix="/api/admin/course-materials", tags=["Course Material Reviews"])


def _get_material(db: Session, material_id: UUID) -> CourseMaterial:
    material = db.query(CourseMaterial).filter(CourseMaterial.id == material_id).first()
    if material is None:
        raise HTTPException(status_code=404, detail="Course material not found")
    return material


@router.get("", response_model=list[CourseMaterialResponse])
def list_course_materials(
    material_status: CourseMaterialStatus | None = None,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    query = db.query(CourseMaterial)
    if material_status is not None:
        query = query.filter(CourseMaterial.status == material_status)
    return query.order_by(CourseMaterial.created_at.asc()).all()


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

    # Remove the database row first. If the transaction fails, the file remains intact.
    try:
        db.delete(material)
        db.commit()
    except Exception:
        db.rollback()
        raise

    # A missing file does not prevent an administrator from clearing its database entry.
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Material record was deleted, but its stored file could not be removed",
        ) from error
