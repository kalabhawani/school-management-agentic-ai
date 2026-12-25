
from uuid import UUID

from sqlalchemy.orm import Session

from app.database.models import (
    Course,
    CourseFacultyAssignment,
    FacultyProfile,
    User,
)


def assign_faculty_to_course(
    db: Session,
    course_id: UUID,
    faculty_id: UUID,
    assigned_by: UUID,
) -> CourseFacultyAssignment:
    course = db.get(Course, course_id)
    if course is None:
        raise ValueError("Course not found")

    faculty = db.get(User, faculty_id)
    if (
        faculty is None
        or faculty.role != "FACULTY"
        or not faculty.is_active
    ):
        raise ValueError("Active faculty account not found")

    profile = (
        db.query(FacultyProfile)
        .filter(FacultyProfile.user_id == faculty_id)
        .first()
    )

    profile_status = (
        getattr(profile.status, "value", profile.status)
        if profile is not None
        else None
    )

    if profile_status != "APPROVED":
        raise ValueError(
            "Only faculty with an approved profile can be assigned"
        )

    existing = (
        db.query(CourseFacultyAssignment)
        .filter(
            CourseFacultyAssignment.course_id == course_id,
            CourseFacultyAssignment.faculty_id == faculty_id,
        )
        .first()
    )

    if existing is not None:
        raise ValueError("Faculty is already assigned to this course")

    assignment = CourseFacultyAssignment(
        course_id=course_id,
        faculty_id=faculty_id,
        assigned_by=assigned_by,
    )

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return assignment


def get_course_faculty_assignments(
    db: Session,
    course_id: UUID,
) -> list[tuple[CourseFacultyAssignment, str]]:
    return (
        db.query(CourseFacultyAssignment, User.email)
        .join(User, User.id == CourseFacultyAssignment.faculty_id)
        .filter(CourseFacultyAssignment.course_id == course_id)
        .order_by(CourseFacultyAssignment.created_at.desc())
        .all()
    )


def remove_faculty_from_course(
    db: Session,
    course_id: UUID,
    faculty_id: UUID,
) -> bool:
    assignment = (
        db.query(CourseFacultyAssignment)
        .filter(
            CourseFacultyAssignment.course_id == course_id,
            CourseFacultyAssignment.faculty_id == faculty_id,
        )
        .first()
    )

    if assignment is None:
        return False

    db.delete(assignment)
    db.commit()

    return True
