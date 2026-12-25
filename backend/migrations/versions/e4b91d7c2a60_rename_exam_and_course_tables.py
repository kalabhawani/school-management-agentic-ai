"""Rename exam catalogue and faculty course tables without recreating data.

Revision ID: e4b91d7c2a60
Revises: d7f3a9c21b40
"""

from collections.abc import Sequence

from alembic import op

revision: str = "e4b91d7c2a60"
down_revision: str | Sequence[str] | None = "d7f3a9c21b40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Rename the parent catalogue first so the faculty-created courses can
    # take the now-vacant "courses" table name. PostgreSQL preserves relation
    # OIDs, rows, primary keys, and FK targets during these renames.
    op.execute("ALTER TABLE courses RENAME TO exams")
    op.execute("ALTER TABLE course_batches RENAME TO courses")
    op.execute("ALTER TABLE batch_purchases RENAME TO course_purchases")

    op.execute("ALTER TYPE course_batch_status RENAME TO course_status")
    op.execute(
        "ALTER TYPE batch_purchase_status RENAME TO course_purchase_status"
    )

    # Parent exam catalogue constraints and indexes.
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT courses_pkey TO exams_pkey"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "ck_courses_price_nonnegative TO ck_exams_price_nonnegative"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "ck_courses_status_allowed TO ck_exams_status_allowed"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "courses_created_by_fkey TO exams_created_by_fkey"
    )
    op.execute("ALTER INDEX ix_courses_status RENAME TO ix_exams_status")
    op.execute("ALTER INDEX ix_courses_category RENAME TO ix_exams_category")
    op.execute(
        "ALTER INDEX ix_courses_created_by RENAME TO ix_exams_created_by"
    )

    # Faculty-created courses (formerly course_batches).
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "course_batches_pkey TO courses_pkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "ck_course_batches_price_nonnegative TO ck_courses_price_nonnegative"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "course_batches_course_id_fkey TO courses_course_id_fkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "course_batches_faculty_id_fkey TO courses_faculty_id_fkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "course_batches_reviewed_by_fkey TO courses_reviewed_by_fkey"
    )
    op.execute(
        "ALTER INDEX ix_course_batches_course_id RENAME TO ix_courses_course_id"
    )
    op.execute(
        "ALTER INDEX ix_course_batches_faculty_id "
        "RENAME TO ix_courses_faculty_id"
    )
    op.execute(
        "ALTER INDEX ix_course_batches_status RENAME TO ix_courses_status"
    )

    # Course purchases (formerly batch_purchases).
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "batch_purchases_pkey TO course_purchases_pkey"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "uq_batch_purchases_student_batch "
        "TO uq_course_purchases_student_batch"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "ck_batch_purchases_amount_nonnegative "
        "TO ck_course_purchases_amount_nonnegative"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "batch_purchases_student_id_fkey "
        "TO course_purchases_student_id_fkey"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "batch_purchases_batch_id_fkey "
        "TO course_purchases_batch_id_fkey"
    )
    op.execute(
        "ALTER INDEX ix_batch_purchases_student_id "
        "RENAME TO ix_course_purchases_student_id"
    )
    op.execute(
        "ALTER INDEX ix_batch_purchases_batch_id "
        "RENAME TO ix_course_purchases_batch_id"
    )
    op.execute(
        "ALTER INDEX ix_batch_purchases_status "
        "RENAME TO ix_course_purchases_status"
    )

    # This FK still points to the same faculty-course rows after the rename.
    op.execute(
        "ALTER TABLE course_materials RENAME CONSTRAINT "
        "fk_course_materials_batch_id_course_batches "
        "TO fk_course_materials_batch_id_courses"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE course_materials RENAME CONSTRAINT "
        "fk_course_materials_batch_id_courses "
        "TO fk_course_materials_batch_id_course_batches"
    )

    op.execute(
        "ALTER INDEX ix_course_purchases_status "
        "RENAME TO ix_batch_purchases_status"
    )
    op.execute(
        "ALTER INDEX ix_course_purchases_batch_id "
        "RENAME TO ix_batch_purchases_batch_id"
    )
    op.execute(
        "ALTER INDEX ix_course_purchases_student_id "
        "RENAME TO ix_batch_purchases_student_id"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "course_purchases_batch_id_fkey "
        "TO batch_purchases_batch_id_fkey"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "course_purchases_student_id_fkey "
        "TO batch_purchases_student_id_fkey"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "ck_course_purchases_amount_nonnegative "
        "TO ck_batch_purchases_amount_nonnegative"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "uq_course_purchases_student_batch "
        "TO uq_batch_purchases_student_batch"
    )
    op.execute(
        "ALTER TABLE course_purchases RENAME CONSTRAINT "
        "course_purchases_pkey TO batch_purchases_pkey"
    )
    op.execute(
        "ALTER INDEX ix_course_purchases_status "
        "RENAME TO ix_batch_purchases_status"
    )
    op.execute(
        "ALTER INDEX ix_course_purchases_batch_id "
        "RENAME TO ix_batch_purchases_batch_id"
    )
    op.execute(
        "ALTER INDEX ix_course_purchases_student_id "
        "RENAME TO ix_batch_purchases_student_id"
    )

    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "courses_reviewed_by_fkey TO course_batches_reviewed_by_fkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "courses_faculty_id_fkey TO course_batches_faculty_id_fkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "courses_course_id_fkey TO course_batches_course_id_fkey"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "ck_courses_price_nonnegative "
        "TO ck_course_batches_price_nonnegative"
    )
    op.execute(
        "ALTER TABLE courses RENAME CONSTRAINT "
        "courses_pkey TO course_batches_pkey"
    )
    op.execute(
        "ALTER INDEX ix_courses_status RENAME TO ix_course_batches_status"
    )
    op.execute(
        "ALTER INDEX ix_courses_faculty_id "
        "RENAME TO ix_course_batches_faculty_id"
    )
    op.execute(
        "ALTER INDEX ix_courses_course_id "
        "RENAME TO ix_course_batches_course_id"
    )

    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "exams_created_by_fkey TO courses_created_by_fkey"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "ck_exams_status_allowed TO ck_courses_status_allowed"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "ck_exams_price_nonnegative TO ck_courses_price_nonnegative"
    )
    op.execute(
        "ALTER TABLE exams RENAME CONSTRAINT "
        "exams_pkey TO courses_pkey"
    )
    op.execute(
        "ALTER INDEX ix_exams_created_by RENAME TO ix_courses_created_by"
    )
    op.execute(
        "ALTER INDEX ix_exams_category RENAME TO ix_courses_category"
    )
    op.execute("ALTER INDEX ix_exams_status RENAME TO ix_courses_status")

    op.execute(
        "ALTER TYPE course_purchase_status RENAME TO batch_purchase_status"
    )
    op.execute("ALTER TYPE course_status RENAME TO course_batch_status")

    op.execute("ALTER TABLE course_purchases RENAME TO batch_purchases")
    op.execute("ALTER TABLE courses RENAME TO course_batches")
    op.execute("ALTER TABLE exams RENAME TO courses")
