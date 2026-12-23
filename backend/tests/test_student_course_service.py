
from decimal import Decimal
from uuid import uuid4

import pytest

from app.database.models import Course, Student, User
from app.services.student_course_service import (
    AlreadyEnrolledError,
    CourseNotAvailableError,
    EnrollmentNotFoundError,
    cancel_student_enrollment,
    enroll_student,
    get_student_course,
    get_student_enrollment,
    list_student_courses,
    list_student_enrollments,
)


@pytest.fixture
def admin_user(db_session):
    user = User(
        email=f"admin-{uuid4()}@example.com",
        password_hash="test-password-hash",
        role="SUPER_ADMIN",
        is_active=True,
    )

    db_session.add(user)
    db_session.flush()

    return user


@pytest.fixture
def student(db_session):
    student = Student(
        full_name="Test Student",
        email=f"student-{uuid4()}@example.com",
        password_hash="test-password-hash",
        is_active=True,
    )

    db_session.add(student)
    db_session.flush()

    return student


@pytest.fixture
def published_course(db_session, admin_user):
    course = Course(
        created_by=admin_user.id,
        title="Python Programming",
        description="Python fundamentals",
        category="Programming",
        price=Decimal("999.00"),
        status="PUBLISHED",
    )

    db_session.add(course)
    db_session.flush()

    return course


@pytest.fixture
def draft_course(db_session, admin_user):
    course = Course(
        created_by=admin_user.id,
        title="Draft Course",
        description="Not yet published",
        category="Programming",
        price=Decimal("499.00"),
        status="DRAFT",
    )

    db_session.add(course)
    db_session.flush()

    return course


def test_successful_enrollment(
    db_session,
    student,
    published_course,
):
    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    assert enrollment.id is not None
    assert enrollment.student_id == student.id
    assert enrollment.course_id == published_course.id
    assert enrollment.status == "ACTIVE"


def test_duplicate_enrollment(
    db_session,
    student,
    published_course,
):
    enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    with pytest.raises(AlreadyEnrolledError):
        enroll_student(
            db=db_session,
            student_id=student.id,
            course_id=published_course.id,
        )


def test_enrollment_in_draft_course_fails(
    db_session,
    student,
    draft_course,
):
    with pytest.raises(CourseNotAvailableError):
        enroll_student(
            db=db_session,
            student_id=student.id,
            course_id=draft_course.id,
        )


def test_enrollment_in_nonexistent_course_fails(
    db_session,
    student,
):
    with pytest.raises(CourseNotAvailableError):
        enroll_student(
            db=db_session,
            student_id=student.id,
            course_id=uuid4(),
        )


def test_cancel_enrollment(
    db_session,
    student,
    published_course,
):
    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    cancelled = cancel_student_enrollment(
        db=db_session,
        student_id=student.id,
        enrollment_id=enrollment.id,
    )

    assert cancelled.status == "CANCELLED"


def test_reactivate_cancelled_enrollment(
    db_session,
    student,
    published_course,
):
    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    cancel_student_enrollment(
        db=db_session,
        student_id=student.id,
        enrollment_id=enrollment.id,
    )

    reactivated = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    assert reactivated.id == enrollment.id
    assert reactivated.status == "ACTIVE"


def test_cannot_cancel_already_cancelled_enrollment(
    db_session,
    student,
    published_course,
):
    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    cancel_student_enrollment(
        db=db_session,
        student_id=student.id,
        enrollment_id=enrollment.id,
    )

    with pytest.raises(AlreadyEnrolledError):
        cancel_student_enrollment(
            db=db_session,
            student_id=student.id,
            enrollment_id=enrollment.id,
        )


def test_get_student_enrollment(
    db_session,
    student,
    published_course,
):
    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    result = get_student_enrollment(
        db=db_session,
        student_id=student.id,
        enrollment_id=enrollment.id,
    )

    assert result.id == enrollment.id
    assert result.course.id == published_course.id


def test_student_cannot_access_another_students_enrollment(
    db_session,
    student,
    published_course,
):
    another_student = Student(
        full_name="Another Student",
        email=f"another-{uuid4()}@example.com",
        password_hash="test-password-hash",
        is_active=True,
    )

    db_session.add(another_student)
    db_session.flush()

    enrollment = enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    with pytest.raises(EnrollmentNotFoundError):
        get_student_enrollment(
            db=db_session,
            student_id=another_student.id,
            enrollment_id=enrollment.id,
        )


def test_list_student_enrollments(
    db_session,
    student,
    published_course,
):
    enroll_student(
        db=db_session,
        student_id=student.id,
        course_id=published_course.id,
    )

    enrollments = list_student_enrollments(
        db=db_session,
        student_id=student.id,
    )

    assert len(enrollments) == 1
    assert enrollments[0].course_id == published_course.id


def test_list_student_courses_returns_only_published_courses(
    db_session,
    published_course,
    draft_course,
):
    courses = list_student_courses(
        db=db_session,
    )

    course_ids = {course.id for course in courses}

    assert published_course.id in course_ids
    assert draft_course.id not in course_ids


def test_get_student_course(
    db_session,
    published_course,
):
    course = get_student_course(
        db=db_session,
        course_id=published_course.id,
    )

    assert course.id == published_course.id


def test_get_unpublished_student_course_fails(
    db_session,
    draft_course,
):
    with pytest.raises(CourseNotAvailableError):
        get_student_course(
            db=db_session,
            course_id=draft_course.id,
        )
