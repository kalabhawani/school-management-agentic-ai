"""Add state-aware government exam updates.

Revision ID: b7c9d2e4f610
Revises: f6a1c2d9e840
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "b7c9d2e4f610"
down_revision: str | Sequence[str] | None = "f6a1c2d9e840"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "government_exam_updates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("title", sa.String(length=250), nullable=False),
        sa.Column("authority", sa.String(length=200), nullable=False),
        sa.Column("recruitment_level", sa.String(length=20), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("notification_date", sa.Date(), nullable=True),
        sa.Column("application_start_date", sa.Date(), nullable=True),
        sa.Column("application_end_date", sa.Date(), nullable=True),
        sa.Column("fee_payment_last_date", sa.Date(), nullable=True),
        sa.Column("exam_date", sa.Date(), nullable=True),
        sa.Column("qualification", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.String(length=2048), nullable=False),
        sa.Column("notification_url", sa.String(length=2048), nullable=True),
        sa.Column("application_url", sa.String(length=2048), nullable=True),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_government_exam_updates_level_state",
        "government_exam_updates",
        ["recruitment_level", "state"],
    )
    op.create_index(
        "ix_government_exam_updates_published",
        "government_exam_updates",
        ["is_published"],
    )


def downgrade() -> None:
    op.drop_index("ix_government_exam_updates_published", table_name="government_exam_updates")
    op.drop_index("ix_government_exam_updates_level_state", table_name="government_exam_updates")
    op.drop_table("government_exam_updates")
