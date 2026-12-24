
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.database.models.faculty_profile import (
    FacultyProfile,
    FacultyProfileStatus,
)


class FacultyReviewError(Exception):
    pass


def list_pending_profiles(db: Session) -> list[FacultyProfile]:
    return (
        db.query(FacultyProfile)
        .options(joinedload(FacultyProfile.user))
        .filter(
            FacultyProfile.status == FacultyProfileStatus.PENDING
        )
        .order_by(FacultyProfile.created_at.asc())
        .all()
    )


def get_profile_for_review(
    db: Session,
    profile_id: UUID,
) -> FacultyProfile:
    profile = (
        db.query(FacultyProfile)
        .options(joinedload(FacultyProfile.user))
        .filter(FacultyProfile.id == profile_id)
        .first()
    )

    if profile is None:
        raise FacultyReviewError("Faculty profile not found")

    return profile


def _get_pending_profile(
    db: Session,
    profile_id: UUID,
    reviewer_id: UUID,
) -> FacultyProfile:
    profile = get_profile_for_review(db, profile_id)

    if profile.user_id == reviewer_id:
        raise FacultyReviewError(
            "Reviewers cannot review their own faculty profile"
        )

    if profile.status != FacultyProfileStatus.PENDING:
        raise FacultyReviewError(
            "Only pending faculty profiles can be reviewed"
        )

    return profile


def _save_review(
    db: Session,
    profile: FacultyProfile,
) -> FacultyProfile:
    try:
        db.commit()
        db.refresh(profile)
    except Exception:
        db.rollback()
        raise

    return profile


def approve_profile(
    db: Session,
    profile_id: UUID,
    reviewer_id: UUID,
    comment: str | None = None,
) -> FacultyProfile:
    profile = _get_pending_profile(
        db,
        profile_id,
        reviewer_id,
    )

    profile.status = FacultyProfileStatus.APPROVED
    profile.reviewed_at = datetime.now(UTC)
    profile.reviewed_by = reviewer_id
    profile.review_comment = comment.strip() if comment else None
    profile.rejection_reason = None

    return _save_review(db, profile)


def reject_profile(
    db: Session,
    profile_id: UUID,
    reviewer_id: UUID,
    reason: str,
) -> FacultyProfile:
    profile = _get_pending_profile(
        db,
        profile_id,
        reviewer_id,
    )

    normalized_reason = reason.strip()

    if not normalized_reason:
        raise FacultyReviewError(
            "Rejection reason is required"
        )

    profile.status = FacultyProfileStatus.REJECTED
    profile.reviewed_at = datetime.now(UTC)
    profile.reviewed_by = reviewer_id
    profile.review_comment = normalized_reason
    profile.rejection_reason = normalized_reason

    return _save_review(db, profile)


def request_profile_changes(
    db: Session,
    profile_id: UUID,
    reviewer_id: UUID,
    comment: str,
) -> FacultyProfile:
    profile = _get_pending_profile(
        db,
        profile_id,
        reviewer_id,
    )

    normalized_comment = comment.strip()

    if not normalized_comment:
        raise FacultyReviewError(
            "Change request comment is required"
        )

    profile.status = FacultyProfileStatus.CHANGES_REQUESTED
    profile.reviewed_at = datetime.now(UTC)
    profile.reviewed_by = reviewer_id
    profile.review_comment = normalized_comment
    profile.rejection_reason = None

    return _save_review(db, profile)
