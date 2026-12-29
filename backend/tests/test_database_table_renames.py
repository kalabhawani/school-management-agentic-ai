from app.database.models import (
    BatchPurchase,
    Course,
    CourseBatch,
    CourseFacultyAssignment,
    CourseMaterial,
    Enrollment,
)


def _foreign_key_target(column):
    return next(iter(column.foreign_keys)).target_fullname


def test_exam_catalogue_and_faculty_courses_use_distinct_tables():
    assert Course.__tablename__ == "exams"
    assert CourseBatch.__tablename__ == "courses"


def test_exam_banner_url_is_optional():
    assert "banner_url" in Course.__table__.c
    assert Course.__table__.c.banner_url.nullable is True


def test_course_purchase_table_and_enum_names():
    assert BatchPurchase.__tablename__ == "course_purchases"
    assert BatchPurchase.__table__.c.status.type.name == (
        "course_purchase_status"
    )
    assert CourseBatch.__table__.c.status.type.name == "course_status"


def test_parent_exam_foreign_keys_target_exams():
    assert (
        _foreign_key_target(CourseBatch.__table__.c.course_id) == "exams.id"
    )
    assert (
        _foreign_key_target(CourseFacultyAssignment.__table__.c.course_id)
        == "exams.id"
    )
    assert (
        _foreign_key_target(CourseMaterial.__table__.c.course_id) == "exams.id"
    )
    assert (
        _foreign_key_target(Enrollment.__table__.c.course_id) == "exams.id"
    )


def test_faculty_course_foreign_keys_target_courses():
    assert (
        _foreign_key_target(CourseMaterial.__table__.c.batch_id) == "courses.id"
    )
    assert (
        _foreign_key_target(BatchPurchase.__table__.c.batch_id) == "courses.id"
    )
