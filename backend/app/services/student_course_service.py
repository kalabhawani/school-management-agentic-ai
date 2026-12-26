from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.models import (
    BatchPurchase,
    BatchPurchaseStatus,
    Course,
    CourseBatch,
    CourseBatchStatus,
    Enrollment,
    FacultyProfile,
)
from app.services.course_service import (
    get_published_course,
    get_published_courses,
)


class StudentCourseError(Exception):
    pass


class CourseNotAvailableError(StudentCourseError):
    pass


class AlreadyEnrolledError(StudentCourseError):
    pass


class EnrollmentNotFoundError(StudentCourseError):
    pass


def list_student_courses(
    db: Session,
    skip: int = 0,
    limit: int = 20,
) -> list[Course]:
    return get_published_courses(db=db, skip=skip, limit=limit)


def get_student_course(db: Session, course_id: UUID) -> Course:
    course = get_published_course(db=db, course_id=course_id)
    if course is None:
        raise CourseNotAvailableError("Published course not found")
    return course


def list_exam_course_catalog(db: Session, exam_id: UUID) -> list[tuple]:
    """Return approved faculty Courses belonging to a published Exam."""
    return (
        db.query(CourseBatch, Course.title, FacultyProfile.full_name)
        .join(Course, Course.id == CourseBatch.course_id)
        .outerjoin(FacultyProfile, FacultyProfile.user_id == CourseBatch.faculty_id)
        .filter(
            CourseBatch.course_id == exam_id,
            CourseBatch.status == CourseBatchStatus.APPROVED,
            Course.status == "PUBLISHED",
        )
        .order_by(CourseBatch.created_at.desc())
        .all()
    )


def list_student_accessible_courses(db: Session, student_id: UUID) -> list[tuple]:
    """Return free approved Courses and Courses with confirmed purchases."""
    purchase_join = and_(
        BatchPurchase.batch_id == CourseBatch.id,
        BatchPurchase.student_id == student_id,
        BatchPurchase.status == BatchPurchaseStatus.CONFIRMED,
    )
    return (
        db.query(CourseBatch, Course.title, FacultyProfile.full_name)
        .join(Course, Course.id == CourseBatch.course_id)
        .outerjoin(FacultyProfile, FacultyProfile.user_id == CourseBatch.faculty_id)
        .outerjoin(BatchPurchase, purchase_join)
        .filter(
            CourseBatch.status == CourseBatchStatus.APPROVED,
            Course.status == "PUBLISHED",
            or_(CourseBatch.price == 0, BatchPurchase.id.isnot(None)),
        )
        .distinct()
        .order_by(CourseBatch.created_at.desc())
        .all()
    )


def enroll_student(db: Session, student_id: UUID, course_id: UUID) -> Enrollment:
    course_statement = (
        select(Course)
        .where(Course.id == course_id, Course.status == "PUBLISHED")
        .with_for_update()
    )
    course = db.scalar(course_statement)
    if course is None:
        raise CourseNotAvailableError("Published course not found")

    enrollment_statement = (
        select(Enrollment)
        .where(
            Enrollment.student_id == student_id,
            Enrollment.course_id == course_id,
        )
        .with_for_update()
    )
    enrollment = db.scalar(enrollment_statement)
    if enrollment is not None:
        if enrollment.status == "ACTIVE":
            raise AlreadyEnrolledError("Student is already enrolled in this course")
        enrollment.status = "ACTIVE"
    else:
        enrollment = Enrollment(
            student_id=student_id,
            course_id=course_id,
            status="ACTIVE",
        )
        db.add(enrollment)

    try:
        db.commit()
        db.refresh(enrollment)
    except Exception:
        db.rollback()
        raise
    return enrollment


def list_student_enrollments(db: Session, student_id: UUID) -> list[Enrollment]:
    statement = (
        select(Enrollment)
        .options(joinedload(Enrollment.course))
        .where(Enrollment.student_id == student_id)
        .order_by(Enrollment.created_at.desc())
    )
    return list(db.scalars(statement).all())


def get_student_enrollment(
    db: Session,
    student_id: UUID,
    enrollment_id: UUID,
) -> Enrollment:
    statement = (
        select(Enrollment)
        .options(joinedload(Enrollment.course))
        .where(Enrollment.id == enrollment_id, Enrollment.student_id == student_id)
    )
    enrollment = db.scalar(statement)
    if enrollment is None:
        raise EnrollmentNotFoundError("Enrollment not found")
    return enrollment


def cancel_student_enrollment(
    db: Session,
    student_id: UUID,
    enrollment_id: UUID,
) -> Enrollment:
    statement = (
        select(Enrollment)
        .where(Enrollment.id == enrollment_id, Enrollment.student_id == student_id)
        .with_for_update()
    )
    enrollment = db.scalar(statement)
    if enrollment is None:
        raise EnrollmentNotFoundError("Enrollment not found")
    if enrollment.status == "CANCELLED":
        raise AlreadyEnrolledError("Enrollment is already cancelled")
    enrollment.status = "CANCELLED"
    try:
        db.commit()
        db.refresh(enrollment)
    except Exception:
        db.rollback()
        raise
    return enrollment
