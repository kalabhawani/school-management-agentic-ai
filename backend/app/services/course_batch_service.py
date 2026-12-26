from uuid import UUID

from sqlalchemy.orm import Session

from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    CourseFacultyAssignment,
    CourseMaterial,
    CourseMaterialStatus,
)

EDITABLE_STATUSES = {
    CourseBatchStatus.DRAFT,
    CourseBatchStatus.CHANGES_REQUESTED,
    CourseBatchStatus.REJECTED,
}


def _get_assigned_course(
    db: Session,
    course_id: UUID,
    faculty_id: UUID,
) -> Course:
    course = db.get(Course, course_id)

    if course is None:
        raise ValueError("Course not found")

    assignment = (
        db.query(CourseFacultyAssignment)
        .filter(
            CourseFacultyAssignment.course_id == course_id,
            CourseFacultyAssignment.faculty_id == faculty_id,
        )
        .first()
    )

    if assignment is None:
        raise ValueError(
            "You are not assigned to this course"
        )

    return course


def _get_faculty_batch(
    db: Session,
    batch_id: UUID,
    faculty_id: UUID,
) -> CourseBatch:
    batch = (
        db.query(CourseBatch)
        .filter(
            CourseBatch.id == batch_id,
            CourseBatch.faculty_id == faculty_id,
        )
        .first()
    )

    if batch is None:
        raise ValueError("Batch not found")

    return batch


def _ensure_editable(batch: CourseBatch) -> None:
    if batch.status not in EDITABLE_STATUSES:
        raise ValueError(
            "This batch cannot be modified in its current status"
        )


def create_batch(
    db: Session,
    faculty_id: UUID,
    data,
) -> CourseBatch:
    _get_assigned_course(
        db,
        data.course_id,
        faculty_id,
    )

    batch = CourseBatch(
        course_id=data.course_id,
        faculty_id=faculty_id,
        name=data.name,
        description=data.description,
        schedule=data.schedule,
        duration=data.duration,
        price=data.price,
        status=CourseBatchStatus.DRAFT,
    )

    try:
        db.add(batch)
        db.commit()
        db.refresh(batch)
    except Exception:
        db.rollback()
        raise

    return batch


def list_faculty_batches(
    db: Session,
    faculty_id: UUID,
    course_id: UUID | None = None,
) -> list[CourseBatch]:
    query = db.query(CourseBatch).filter(
        CourseBatch.faculty_id == faculty_id
    )

    if course_id is not None:
        query = query.filter(
            CourseBatch.course_id == course_id
        )

    return query.order_by(
        CourseBatch.created_at.desc()
    ).all()


def get_faculty_batch(
    db: Session,
    batch_id: UUID,
    faculty_id: UUID,
) -> CourseBatch:
    return _get_faculty_batch(
        db,
        batch_id,
        faculty_id,
    )


def update_batch(
    db: Session,
    batch_id: UUID,
    faculty_id: UUID,
    updates: dict,
) -> CourseBatch:
    batch = _get_faculty_batch(
        db,
        batch_id,
        faculty_id,
    )

    _ensure_editable(batch)

    for field, value in updates.items():
        if value is not None:
            setattr(batch, field, value)

    try:
        db.commit()
        db.refresh(batch)
    except Exception:
        db.rollback()
        raise

    return batch


def submit_batch(
    db: Session,
    batch_id: UUID,
    faculty_id: UUID,
) -> CourseBatch:
    batch = _get_faculty_batch(
        db,
        batch_id,
        faculty_id,
    )

    _ensure_editable(batch)

    if not all(
        [
            batch.name.strip(),
            batch.description.strip(),
            batch.schedule.strip(),
            batch.duration.strip(),
        ]
    ):
        raise ValueError(
            "Complete all course details before submitting"
        )

    materials = db.query(CourseMaterial).filter(
        CourseMaterial.batch_id == batch.id,
    ).all()
    if not materials:
        raise ValueError(
            "Upload at least one PDF or video before submitting the course"
        )

    if any(
        material.status == CourseMaterialStatus.APPROVED
        for material in materials
    ):
        raise ValueError(
            "Approved course materials cannot be resubmitted as a new course version"
        )

    batch.status = CourseBatchStatus.PENDING

    # Clear previous review information when resubmitting.
    batch.reviewed_by = None
    batch.reviewed_at = None
    batch.review_comment = None

    try:
        db.commit()
        db.refresh(batch)
    except Exception:
        db.rollback()
        raise

    return batch