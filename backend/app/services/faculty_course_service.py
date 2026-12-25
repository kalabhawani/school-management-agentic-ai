from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Course, CourseFacultyAssignment


def get_assigned_courses(
    db: Session,
    faculty_id: UUID,
) -> list[Course]:
    statement = (
        select(Course)
        .join(
            CourseFacultyAssignment,
            CourseFacultyAssignment.course_id == Course.id,
        )
        .where(
            CourseFacultyAssignment.faculty_id == faculty_id,
        )
        .order_by(Course.created_at.desc())
    )

    return list(db.scalars(statement).all())