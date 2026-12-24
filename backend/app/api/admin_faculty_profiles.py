
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import User
from app.database.models.faculty_profile import FacultyProfile
from app.schemas.faculty_profile import FacultyProfileResponse
from app.schemas.faculty_review import (
    FacultyProfileApprovalRequest,
    FacultyProfileChangesRequest,
    FacultyProfileRejectionRequest,
    FacultyProfileReviewItem,
)
from app.services import faculty_review_service
from app.services.faculty_review_service import FacultyReviewError

router = APIRouter(
    prefix="/api/admin/faculty-profiles",
    tags=["Faculty Profile Reviews"],
)


def _review_item(
    profile: FacultyProfile,
) -> FacultyProfileReviewItem:
    return FacultyProfileReviewItem(
        faculty_email=profile.user.email,
        profile=FacultyProfileResponse.model_validate(profile),
    )


def _handle_review_error(error: FacultyReviewError) -> HTTPException:
    if str(error) == "Faculty profile not found":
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
    response_model=list[FacultyProfileReviewItem],
)
def list_pending_faculty_profiles(
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
) -> list[FacultyProfileReviewItem]:
    profiles = faculty_review_service.list_pending_profiles(db)

    return [_review_item(profile) for profile in profiles]


@router.get(
    "/{profile_id}",
    response_model=FacultyProfileReviewItem,
)
def get_faculty_profile(
    profile_id: UUID,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
) -> FacultyProfileReviewItem:
    try:
        profile = faculty_review_service.get_profile_for_review(
            db,
            profile_id,
        )
        return _review_item(profile)
    except FacultyReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{profile_id}/approve",
    response_model=FacultyProfileReviewItem,
)
def approve_faculty_profile(
    profile_id: UUID,
    data: FacultyProfileApprovalRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
) -> FacultyProfileReviewItem:
    try:
        profile = faculty_review_service.approve_profile(
            db,
            profile_id,
            reviewer.id,
            data.comment,
        )
        return _review_item(profile)
    except FacultyReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{profile_id}/reject",
    response_model=FacultyProfileReviewItem,
)
def reject_faculty_profile(
    profile_id: UUID,
    data: FacultyProfileRejectionRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
) -> FacultyProfileReviewItem:
    try:
        profile = faculty_review_service.reject_profile(
            db,
            profile_id,
            reviewer.id,
            data.reason,
        )
        return _review_item(profile)
    except FacultyReviewError as error:
        raise _handle_review_error(error) from None


@router.post(
    "/{profile_id}/request-changes",
    response_model=FacultyProfileReviewItem,
)
def request_faculty_profile_changes(
    profile_id: UUID,
    data: FacultyProfileChangesRequest,
    reviewer: User = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
) -> FacultyProfileReviewItem:
    try:
        profile = faculty_review_service.request_profile_changes(
            db,
            profile_id,
            reviewer.id,
            data.comment,
        )
        return _review_item(profile)
    except FacultyReviewError as error:
        raise _handle_review_error(error) from None
