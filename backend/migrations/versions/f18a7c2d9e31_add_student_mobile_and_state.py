"""Add student mobile number and state for student app registration.

Revision ID: f18a7c2d9e31
Revises: e4b91d7c2a60
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f18a7c2d9e31"
down_revision: str | Sequence[str] | None = "e4b91d7c2a60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("students", sa.Column("mobile_number", sa.String(length=16), nullable=True))
    op.add_column("students", sa.Column("state", sa.String(length=80), nullable=True))
    op.create_index(
        "uq_students_mobile_number",
        "students",
        ["mobile_number"],
        unique=True,
        postgresql_where=sa.text("mobile_number IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_students_mobile_number", table_name="students")
    op.drop_column("students", "state")
    op.drop_column("students", "mobile_number")
