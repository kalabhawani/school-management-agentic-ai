from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password
from app.database.models import (
    Course,
    CourseBatch,
    CourseMaterial,
    RefreshToken,
    User,
)
from app.schemas.admin_faculty import FacultyCreate


def create_faculty(
    db: Session,
    data: FacultyCreate,
) -> User:
    email = data.normalized_email()

    existing_faculty = (
        db.query(User)
        .filter(func.lower(User.email) == email)
        .first()
    )

    if existing_faculty is not None:
        raise ValueError("An account with this email already exists")

    faculty = User(
        email=email,
        password_hash=hash_password(data.password),
        role="FACULTY",
        is_active=True,
    )
    db.add(faculty)

    try:
        db.commit()
        db.refresh(faculty)
    except IntegrityError as error:
        db.rollback()
        raise ValueError(
            "An account with this email already exists"
        ) from error

    return faculty


def list_faculty_accounts(db: Session) -> list[User]:
    return (
        db.query(User)
        .options(joinedload(User.faculty_profile))
        .filter(User.role == "FACULTY")
        .order_by(User.created_at.desc())
        .all()
    )


def list_faculty_courses(db: Session, faculty_id: UUID) -> list[tuple]:
    """Return all faculty-created Courses with their parent Exam and material count."""
    statement = (
        select(
            CourseBatch,
            Course.title,
            func.count(CourseMaterial.id).label("materials_count"),
        )
        .join(Course, Course.id == CourseBatch.course_id)
        .outerjoin(CourseMaterial, CourseMaterial.batch_id == CourseBatch.id)
        .where(CourseBatch.faculty_id == faculty_id)
        .group_by(CourseBatch.id, Course.title)
        .order_by(CourseBatch.created_at.desc())
    )
    return list(db.execute(statement).all())


def deactivate_faculty(db: Session, faculty_id: UUID) -> User:
    """Disable a faculty login and revoke all refresh tokens without deleting history."""
    faculty = db.scalar(
        select(User)
        .where(User.id == faculty_id, User.role == "FACULTY")
        .with_for_update()
    )
    if faculty is None:
        raise ValueError("Faculty account not found")

    if not faculty.is_active:
        return faculty

    now = datetime.now(UTC)
    faculty.is_active = False
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == faculty_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    try:
        db.commit()
        db.refresh(faculty)
    except Exception:
        db.rollback()
        raise

    return faculty
