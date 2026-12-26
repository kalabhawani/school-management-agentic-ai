
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import User
from app.schemas.admin_batch import (
    AdminBatchApprovalRequest,
    AdminBatchChangesRequest,
    AdminBatchRejectionRequest,
    AdminBatchReviewItem,
)
from app.schemas.course_batch import CourseBatchResponse
from app.services import admin_batch_service
from app.services.admin_batch_service import AdminBatchReviewError

router = APIRouter(
    prefix="/api/admin/batches",
    tags=["Batch Reviews"],
)


def _review_item(result) -> AdminBatchReviewItem:
    batch, course_title, faculty_email, materials = result

    return AdminBatchReviewItem(
        batch=CourseBatchResponse.model_validate(batch),
        course_title=course_title,
        faculty_email=faculty_email,
        materials=materials,
    )


def _get_review_item(
    db: Session,
    batch_id: UUID,
) -> AdminBatchReviewItem:
    result = admin_batch_service.get_batch_for_review(
        db,
        batch_id,
    )
    return _review_item(result)


def _handle_review_error(
    error: AdminBatchReviewError,
) -> HTTPException:
    if str(error) == "Batch not found":
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error),
    )


@router.get(
    "",
    response_model=list[AdminBatchReviewItem],
)
def list_pending_batches(
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    results = admin_batch_service.list_pending_batches(db)
    return [_review_item(result) for result in results]


@router.get(
    "/{batch_id}",
    response_model=AdminBatchReviewItem,
)
def get_batch_for_review(
    batch_id: UUID,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    try:
        return _get_review_item(db, batch_id)
    except AdminBatchReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{batch_id}/approve",
    response_model=AdminBatchReviewItem,
)
def approve_batch(
    batch_id: UUID,
    data: AdminBatchApprovalRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    try:
        admin_batch_service.approve_batch(
            db,
            batch_id,
            reviewer.id,
            data.comment,
        )
        return _get_review_item(db, batch_id)
    except AdminBatchReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{batch_id}/reject",
    response_model=AdminBatchReviewItem,
)
def reject_batch(
    batch_id: UUID,
    data: AdminBatchRejectionRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    try:
        admin_batch_service.reject_batch(
            db,
            batch_id,
            reviewer.id,
            data.reason,
        )
        return _get_review_item(db, batch_id)
    except AdminBatchReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{batch_id}/request-changes",
    response_model=AdminBatchReviewItem,
)
def request_batch_changes(
    batch_id: UUID,
    data: AdminBatchChangesRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    try:
        admin_batch_service.request_batch_changes(
            db,
            batch_id,
            reviewer.id,
            data.comment,
        )
        return _get_review_item(db, batch_id)
    except AdminBatchReviewError as error:
        raise _handle_review_error(error) from None
