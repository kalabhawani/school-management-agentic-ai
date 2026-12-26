"""Add student visibility control to faculty-created courses.

Revision ID: f6a1c2d9e840
Revises: e4b91d7c2a60
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "f6a1c2d9e840"
down_revision: str | Sequence[str] | None = "e4b91d7c2a60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "courses",
        sa.Column(
            "student_visible",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    op.drop_column("courses", "student_visible")
