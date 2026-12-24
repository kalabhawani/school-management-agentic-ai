
"""update faculty profile review workflow

Revision ID: 8cdf594c3bb8
Revises: 84252954e8d5
Create Date: 2026-12-24 08:32:55.313529
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "8cdf594c3bb8"
down_revision: str | Sequence[str] | None = "84252954e8d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add the review comment field.
    op.add_column(
        "faculty_profiles",
        sa.Column("review_comment", sa.Text(), nullable=True),
    )

    # PostgreSQL requires enum values to be committed
    # before they can be used as column defaults.
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE faculty_profile_status "
            "ADD VALUE IF NOT EXISTS 'DRAFT' BEFORE 'PENDING'"
        )
        op.execute(
            "ALTER TYPE faculty_profile_status "
            "ADD VALUE IF NOT EXISTS 'CHANGES_REQUESTED' "
            "AFTER 'APPROVED'"
        )

    # Change the default for newly created profiles.
    op.alter_column(
        "faculty_profiles",
        "status",
        existing_type=sa.Enum(
            "PENDING",
            "APPROVED",
            "REJECTED",
            name="faculty_profile_status",
        ),
        server_default="DRAFT",
        existing_nullable=False,
    )


def downgrade() -> None:
    # Convert new statuses to PENDING before reverting the model.
    op.execute(
        """
        UPDATE faculty_profiles
        SET status = 'PENDING'
        WHERE status IN ('DRAFT', 'CHANGES_REQUESTED')
        """
    )

    op.alter_column(
        "faculty_profiles",
        "status",
        existing_type=sa.Enum(
            "DRAFT",
            "PENDING",
            "APPROVED",
            "CHANGES_REQUESTED",
            "REJECTED",
            name="faculty_profile_status",
        ),
        server_default="PENDING",
        existing_nullable=False,
    )

    op.drop_column("faculty_profiles", "review_comment")

    # PostgreSQL does not support directly removing enum values.
    # Keep the additional enum labels; they are harmless after
    # the new statuses have been converted to PENDING.
