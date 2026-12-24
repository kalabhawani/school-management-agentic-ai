
from sqlalchemy.orm import Session

from app.database.models import FacultyProfile, User
from app.database.models.faculty_profile import FacultyProfileStatus
from app.schemas.faculty_profile import (
    FacultyProfileCreate,
    FacultyProfileUpdate,
)


class FacultyProfileError(Exception):
    pass


def get_faculty_profile(
    db: Session,
    faculty: User,
) -> FacultyProfile:
    profile = (
        db.query(FacultyProfile)
        .filter(FacultyProfile.user_id == faculty.id)
        .first()
    )

    if profile is None:
        raise FacultyProfileError("Faculty profile not found")

    return profile


def create_faculty_profile(
    db: Session,
    faculty: User,
    data: FacultyProfileCreate,
) -> FacultyProfile:
    existing_profile = (
        db.query(FacultyProfile)
        .filter(FacultyProfile.user_id == faculty.id)
        .first()
    )

    if existing_profile is not None:
        raise FacultyProfileError(
            "Faculty profile already exists"
        )

    profile = FacultyProfile(
        user_id=faculty.id,
        full_name=data.full_name.strip(),
        phone=data.phone,
        qualification=data.qualification,
        experience=data.experience,
        specialization=data.specialization,
        bio=data.bio,
        status=FacultyProfileStatus.DRAFT,
    )

    db.add(profile)

    try:
        db.commit()
        db.refresh(profile)
    except Exception:
        db.rollback()
        raise

    return profile


def update_faculty_profile(
    db: Session,
    faculty: User,
    data: FacultyProfileUpdate,
) -> FacultyProfile:
    profile = get_faculty_profile(db, faculty)

    editable_statuses = {
        FacultyProfileStatus.DRAFT,
        FacultyProfileStatus.CHANGES_REQUESTED,
    }

    if profile.status not in editable_statuses:
        raise FacultyProfileError(
            "Profile cannot be edited in its current status"
        )

    updates = data.model_dump(exclude_unset=True)

    if "full_name" in updates and updates["full_name"] is not None:
        updates["full_name"] = updates["full_name"].strip()

    for field, value in updates.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile


def submit_faculty_profile(
    db: Session,
    faculty: User,
) -> FacultyProfile:
    profile = get_faculty_profile(db, faculty)

    allowed_statuses = {
        FacultyProfileStatus.DRAFT,
        FacultyProfileStatus.CHANGES_REQUESTED,
    }

    if profile.status not in allowed_statuses:
        raise FacultyProfileError(
            "Profile cannot be submitted in its current status"
        )

    if not profile.full_name.strip():
        raise FacultyProfileError(
            "Faculty full name is required"
        )

    profile.status = FacultyProfileStatus.PENDING
    profile.reviewed_at = None
    profile.reviewed_by = None
    profile.review_comment = None
    profile.rejection_reason = None

    db.commit()
    db.refresh(profile)

    return profile
