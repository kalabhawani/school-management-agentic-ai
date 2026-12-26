from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import COURSE_MATERIAL_STORAGE_DIR
from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import Course, CourseBatch, CourseMaterial, CourseMaterialStatus, User
from app.schemas.course_material import (
    CourseMaterialChangesRequest,
    CourseMaterialRejectionRequest,
    CourseMaterialResponse,
    CourseMaterialReviewRequest,
)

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


def _ensure_pending(material: CourseMaterial):
    if material.status != CourseMaterialStatus.PENDING:
        raise HTTPException(status_code=409, detail="Only pending materials can be reviewed")


def _save(material: CourseMaterial, reviewer: User, db: Session, status_value: CourseMaterialStatus, comment: str | None):
    _ensure_pending(material)
    material.status = status_value
    material.reviewed_by = reviewer.id
    material.reviewed_at = datetime.now(UTC)
    material.review_comment = comment.strip() if comment else None
    try:
        db.commit()
        db.refresh(material)
    except Exception:
        db.rollback()
        raise
    return material


@router.post("/{material_id}/approve", response_model=CourseMaterialResponse)
def approve_course_material(
    material_id: UUID,
    data: CourseMaterialReviewRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    material = _get_material(db, material_id)
    return _save(material, reviewer, db, CourseMaterialStatus.APPROVED, data.comment)


@router.post("/{material_id}/reject", response_model=CourseMaterialResponse)
def reject_course_material(
    material_id: UUID,
    data: CourseMaterialRejectionRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    material = _get_material(db, material_id)
    return _save(material, reviewer, db, CourseMaterialStatus.REJECTED, data.reason)


@router.post("/{material_id}/request-changes", response_model=CourseMaterialResponse)
def request_course_material_changes(
    material_id: UUID,
    data: CourseMaterialChangesRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    material = _get_material(db, material_id)
    return _save(material, reviewer, db, CourseMaterialStatus.CHANGES_REQUESTED, data.comment)
