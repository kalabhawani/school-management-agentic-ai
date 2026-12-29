"""Add optional banner image URL to the Exam catalogue.

Revision ID: f5a2c9d7b103
Revises: e4b91d7c2a60
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f5a2c9d7b103"
down_revision: str | Sequence[str] | None = "e4b91d7c2a60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "exams",
        sa.Column("banner_url", sa.String(length=2048), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("exams", "banner_url")
