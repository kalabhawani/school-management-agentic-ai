from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.config import COURSE_MATERIAL_STORAGE_DIR
from app.services.course_service import (
    get_published_course,
    get_published_courses,
)
from app.database.models import (
    BatchPurchase,
    BatchPurchaseStatus,
    Course,
    CourseBatch,
    CourseBatchStatus,
    CourseMaterial,
    CourseMaterialStatus,
    Enrollment,
    FacultyProfile,
)


class StudentCourseError(Exception):
    pass


class CourseNotAvailableError(StudentCourseError):
    pass


class AlreadyEnrolledError(StudentCourseError):
    pass


class EnrollmentNotFoundError(StudentCourseError):
    pass


class StudentCourseNotFoundError(StudentCourseError):
    pass


class StudentMaterialNotFoundError(StudentCourseError):
    pass


def list_student_courses(db: Session, skip: int = 0, limit: int = 20) -> list[Course]:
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
            CourseBatch.student_visible.is_(True),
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
            or_(
                and_(CourseBatch.student_visible.is_(True), CourseBatch.price == 0),
                BatchPurchase.id.isnot(None),
            ),
        )
        .distinct()
        .order_by(CourseBatch.created_at.desc())
        .all()
    )


def get_student_course_detail(db: Session, course_id: UUID, student_id: UUID | None = None) -> tuple:
    row = (
        db.query(
            CourseBatch,
            Course.title,
            Course.thumbnail_url,
            Course.banner_url,
            FacultyProfile.full_name,
        )
        .join(Course, Course.id == CourseBatch.course_id)
        .outerjoin(FacultyProfile, FacultyProfile.user_id == CourseBatch.faculty_id)
        .filter(
            CourseBatch.id == course_id,
            CourseBatch.status == CourseBatchStatus.APPROVED,
            Course.status == "PUBLISHED",
            or_(
                CourseBatch.student_visible.is_(True),
                db.query(BatchPurchase.id).filter(
                    BatchPurchase.batch_id == CourseBatch.id,
                    BatchPurchase.student_id == student_id,
                    BatchPurchase.status == BatchPurchaseStatus.CONFIRMED,
                ).exists(),
            ),
        )
        .first()
    )
    if row is None:
        raise StudentCourseNotFoundError("Approved Course not found")
    return row


def purchase_student_course(db: Session, student_id: UUID, course_id: UUID) -> BatchPurchase:
    course = (
        db.query(CourseBatch)
        .join(Course, Course.id == CourseBatch.course_id)
        .filter(
            CourseBatch.id == course_id,
            CourseBatch.status == CourseBatchStatus.APPROVED,
            Course.status == "PUBLISHED",
        )
        .with_for_update()
        .first()
    )
    if course is None:
        raise StudentCourseNotFoundError("Approved Course not found")

    purchase = (
        db.query(BatchPurchase)
        .filter(
            BatchPurchase.student_id == student_id,
            BatchPurchase.batch_id == course_id,
        )
        .with_for_update()
        .first()
    )
    if purchase is not None and purchase.status == BatchPurchaseStatus.CONFIRMED:
        return purchase

    now = datetime.now(UTC)
    if purchase is None:
        purchase = BatchPurchase(
            student_id=student_id,
            batch_id=course_id,
            amount_paid=course.price,
            currency="INR",
            payment_provider="DEMO",
            payment_reference=f"DEMO-{student_id}-{course_id}",
            status=BatchPurchaseStatus.CONFIRMED,
            confirmed_at=now,
        )
        db.add(purchase)
    else:
        purchase.amount_paid = course.price
        purchase.payment_provider = "DEMO"
        purchase.payment_reference = f"DEMO-{student_id}-{course_id}"
        purchase.status = BatchPurchaseStatus.CONFIRMED
        purchase.confirmed_at = now

    try:
        db.commit()
        db.refresh(purchase)
    except Exception:
        db.rollback()
        raise
    return purchase


def list_student_demo_materials(db: Session, student_id: UUID, course_id: UUID) -> list[CourseMaterial]:
    course, _, _, _, _ = get_student_course_detail(db, course_id, student_id)
    purchase = db.query(BatchPurchase.id).filter(
        BatchPurchase.student_id == student_id,
        BatchPurchase.batch_id == course_id,
        BatchPurchase.status == BatchPurchaseStatus.CONFIRMED,
    ).first()
    if course.price > 0 and purchase is None:
        raise StudentCourseNotFoundError(
            "Purchase this course to access its learning materials"
        )
    return (
        db.query(CourseMaterial)
        .filter(
            CourseMaterial.batch_id == course_id,
            CourseMaterial.status == CourseMaterialStatus.APPROVED,
        )
        .order_by(CourseMaterial.created_at.desc())
        .all()
    )


def get_student_demo_material_path(db: Session, student_id: UUID, course_id: UUID, material_id: UUID) -> tuple[Path, CourseMaterial]:
    materials = list_student_demo_materials(db, student_id, course_id)
    material = next((item for item in materials if item.id == material_id), None)
    if material is None:
        raise StudentMaterialNotFoundError("Approved demo material not found")
    root = COURSE_MATERIAL_STORAGE_DIR.resolve()
    path = (root / material.storage_key).resolve()
    if root not in path.parents or not path.is_file():
        raise StudentMaterialNotFoundError("Demo material file is unavailable")
    return path, material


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
        .where(Enrollment.student_id == student_id, Enrollment.course_id == course_id)
        .with_for_update()
    )
    enrollment = db.scalar(enrollment_statement)
    if enrollment is not None:
        if enrollment.status == "ACTIVE":
            raise AlreadyEnrolledError("Student is already enrolled in this course")
        enrollment.status = "ACTIVE"
    else:
        enrollment = Enrollment(student_id=student_id, course_id=course_id, status="ACTIVE")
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


def get_student_enrollment(db: Session, student_id: UUID, enrollment_id: UUID) -> Enrollment:
    statement = (
        select(Enrollment)
        .options(joinedload(Enrollment.course))
        .where(Enrollment.id == enrollment_id, Enrollment.student_id == student_id)
    )
    enrollment = db.scalar(statement)
    if enrollment is None:
        raise EnrollmentNotFoundError("Enrollment not found")
    return enrollment


def cancel_student_enrollment(db: Session, student_id: UUID, enrollment_id: UUID) -> Enrollment:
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
