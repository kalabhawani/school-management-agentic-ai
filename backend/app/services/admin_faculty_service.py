from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password
from app.database.models import User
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