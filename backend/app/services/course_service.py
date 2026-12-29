from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Course
from app.schemas.course import CourseCreate, CourseUpdate


def create_course(
    db: Session,
    data: CourseCreate,
    created_by: UUID,
) -> Course:
    course = Course(
        **data.model_dump(),
        created_by=created_by,
        status="DRAFT",
    )

    db.add(course)
    db.commit()
    db.refresh(course)

    return course


def get_courses(
    db: Session,
    skip: int = 0,
    limit: int = 20,
) -> list[Course]:
    statement = (
        select(Course)
        .order_by(Course.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_course(
    db: Session,
    course_id: UUID,
) -> Course | None:
    return db.get(Course, course_id)


def update_course(
    db: Session,
    course: Course,
    data: CourseUpdate,
) -> Course:
    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        if field not in {"thumbnail_url", "banner_url"} and value is None:
            raise ValueError(f"{field} cannot be null")

        setattr(course, field, value)

    db.commit()
    db.refresh(course)

    return course


def delete_course(
    db: Session,
    course: Course,
) -> None:
    db.delete(course)
    db.commit()


def change_course_status(
    db: Session,
    course: Course,
    new_status: str,
) -> Course:
    course.status = new_status

    db.commit()
    db.refresh(course)

    return course


def get_published_courses(
    db: Session,
    skip: int = 0,
    limit: int = 20,
) -> list[Course]:
    statement = (
        select(Course)
        .where(Course.status == "PUBLISHED")
        .order_by(Course.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_published_course(
    db: Session,
    course_id: UUID,
) -> Course | None:
    statement = select(Course).where(
        Course.id == course_id,
        Course.status == "PUBLISHED",
    )
    return db.scalar(statement)
