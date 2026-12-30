from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.api.student_exam_updates import _response
from app.database.connection import get_db
from app.database.models import GovernmentExamUpdate, User
from app.schemas.government_exam_update import (
    GovernmentExamUpdateResponse,
    GovernmentExamUpdateWrite,
)

router = APIRouter(prefix="/api/admin/exam-updates", tags=["Admin Exam Updates"])


@router.get("", response_model=list[GovernmentExamUpdateResponse])
def list_exam_updates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from datetime import date
    rows = db.query(GovernmentExamUpdate).order_by(GovernmentExamUpdate.updated_at.desc()).all()
    return [_response(item, date.today()) for item in rows]


@router.post("", response_model=GovernmentExamUpdateResponse, status_code=status.HTTP_201_CREATED)
def create_exam_update(
    data: GovernmentExamUpdateWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = GovernmentExamUpdate(**data.model_dump(mode="json"))
    db.add(item)
    db.commit()
    db.refresh(item)
    from datetime import date
    return _response(item, date.today())


@router.patch("/{update_id}", response_model=GovernmentExamUpdateResponse)
def update_exam_update(
    update_id: UUID,
    data: GovernmentExamUpdateWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.get(GovernmentExamUpdate, update_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Exam update not found")
    for key, value in data.model_dump(mode="json").items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    from datetime import date
    return _response(item, date.today())


@router.delete("/{update_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_exam_update(
    update_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.get(GovernmentExamUpdate, update_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Exam update not found")
    db.delete(item)
    db.commit()
