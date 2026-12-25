
"""add course faculty assignments

Revision ID: b7e2c91a4f60
Revises: 9a4c21d7e630
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7e2c91a4f60"
down_revision: str | Sequence[str] | None = "9a4c21d7e630"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "course_faculty_assignments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("course_id", sa.UUID(), nullable=False),
        sa.Column("faculty_id", sa.UUID(), nullable=False),
        sa.Column("assigned_by", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["faculty_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "course_id",
            "faculty_id",
            name="uq_course_faculty_assignment",
        ),
    )

    op.create_index(
        "ix_course_faculty_assignments_course_id",
        "course_faculty_assignments",
        ["course_id"],
    )
    op.create_index(
        "ix_course_faculty_assignments_faculty_id",
        "course_faculty_assignments",
        ["faculty_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_course_faculty_assignments_faculty_id",
        table_name="course_faculty_assignments",
    )
    op.drop_index(
        "ix_course_faculty_assignments_course_id",
        table_name="course_faculty_assignments",
    )
    op.drop_table("course_faculty_assignments")
