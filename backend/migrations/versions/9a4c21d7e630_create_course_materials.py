
"""create course materials

Revision ID: 9a4c21d7e630
Revises: 8cdf594c3bb8
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "9a4c21d7e630"
down_revision: str | Sequence[str] | None = "8cdf594c3bb8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


course_material_status = sa.Enum(
    "PENDING",
    "APPROVED",
    "REJECTED",
    "CHANGES_REQUESTED",
    name="course_material_status",
)


def upgrade() -> None:
    bind = op.get_bind()


    op.create_table(
        "course_materials",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("course_id", sa.UUID(), nullable=False),
        sa.Column("faculty_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "original_filename",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column(
            "storage_key",
            sa.String(length=500),
            nullable=False,
        ),
        sa.Column(
            "content_type",
            sa.String(length=150),
            nullable=False,
        ),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            course_material_status,
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("reviewed_by", sa.UUID(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_comment", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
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
            ["reviewed_by"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )

    op.create_index(
        "ix_course_materials_course_id",
        "course_materials",
        ["course_id"],
    )
    op.create_index(
        "ix_course_materials_faculty_id",
        "course_materials",
        ["faculty_id"],
    )
    op.create_index(
        "ix_course_materials_status",
        "course_materials",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_course_materials_status",
        table_name="course_materials",
    )
    op.drop_index(
        "ix_course_materials_faculty_id",
        table_name="course_materials",
    )
    op.drop_index(
        "ix_course_materials_course_id",
        table_name="course_materials",
    )
    op.drop_table("course_materials")

    course_material_status.drop(op.get_bind(), checkfirst=True)
