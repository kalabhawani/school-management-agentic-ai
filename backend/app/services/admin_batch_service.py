
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    User,
)


class AdminBatchReviewError(Exception):
    pass


def _batch_query(db: Session):
    return (
        db.query(CourseBatch, Course.title, User.email)
        .join(Course, Course.id == CourseBatch.course_id)
        .join(User, User.id == CourseBatch.faculty_id)
    )


def list_pending_batches(db: Session):
    return (
        _batch_query(db)
        .filter(CourseBatch.status == CourseBatchStatus.PENDING)
        .order_by(CourseBatch.created_at.asc())
        .all()
    )


def get_batch_for_review(db: Session, batch_id: UUID):
    result = (
        _batch_query(db)
        .filter(CourseBatch.id == batch_id)
        .first()
    )

    if result is None:
        raise AdminBatchReviewError("Batch not found")

    return result


def _get_pending_batch(
    db: Session,
    batch_id: UUID,
    reviewer_id: UUID,
) -> CourseBatch:
    result = get_batch_for_review(db, batch_id)
    batch = result[0]

    if batch.faculty_id == reviewer_id:
        raise AdminBatchReviewError(
            "Reviewers cannot review their own batches"
        )

    if batch.status != CourseBatchStatus.PENDING:
        raise AdminBatchReviewError(
            "Only pending batches can be reviewed"
        )

    return batch


def _save_review(
    db: Session,
    batch: CourseBatch,
) -> CourseBatch:
    try:
        db.commit()
        db.refresh(batch)
    except Exception:
        db.rollback()
        raise

    return batch


def approve_batch(
    db: Session,
    batch_id: UUID,
    reviewer_id: UUID,
    comment: str | None = None,
) -> CourseBatch:
    batch = _get_pending_batch(
        db,
        batch_id,
        reviewer_id,
    )

    batch.status = CourseBatchStatus.APPROVED
    batch.reviewed_by = reviewer_id
    batch.reviewed_at = datetime.now(UTC)
    batch.review_comment = comment.strip() if comment else None

    return _save_review(db, batch)


def reject_batch(
    db: Session,
    batch_id: UUID,
    reviewer_id: UUID,
    reason: str,
) -> CourseBatch:
    normalized_reason = reason.strip()

    if not normalized_reason:
        raise AdminBatchReviewError(
            "Rejection reason is required"
        )

    batch = _get_pending_batch(
        db,
        batch_id,
        reviewer_id,
    )

    batch.status = CourseBatchStatus.REJECTED
    batch.reviewed_by = reviewer_id
    batch.reviewed_at = datetime.now(UTC)
    batch.review_comment = normalized_reason

    return _save_review(db, batch)


def request_batch_changes(
    db: Session,
    batch_id: UUID,
    reviewer_id: UUID,
    comment: str,
) -> CourseBatch:
    normalized_comment = comment.strip()

    if not normalized_comment:
        raise AdminBatchReviewError(
            "Change request comment is required"
        )

    batch = _get_pending_batch(
        db,
        batch_id,
        reviewer_id,
    )

    batch.status = CourseBatchStatus.CHANGES_REQUESTED
    batch.reviewed_by = reviewer_id
    batch.reviewed_at = datetime.now(UTC)
    batch.review_comment = normalized_comment

    return _save_review(db, batch)
