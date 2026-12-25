"""Add batch purchases and link course materials to batches."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d7f3a9c21b40"
down_revision: str | Sequence[str] | None = "a526d48e539d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


batch_purchase_status = sa.Enum(
    "PENDING",
    "CONFIRMED",
    "FAILED",
    "REFUNDED",
    name="batch_purchase_status",
)


def upgrade() -> None:
    # Existing course materials remain valid because batch_id is nullable.
    op.add_column(
        "course_materials",
        sa.Column("batch_id", sa.UUID(), nullable=True),
    )

    op.create_foreign_key(
        "fk_course_materials_batch_id_course_batches",
        "course_materials",
        "course_batches",
        ["batch_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.create_index(
        "ix_course_materials_batch_id",
        "course_materials",
        ["batch_id"],
    )

    op.create_table(
        "batch_purchases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("student_id", sa.UUID(), nullable=False),
        sa.Column("batch_id", sa.UUID(), nullable=False),
        sa.Column(
            "amount_paid",
            sa.Numeric(10, 2),
            nullable=False,
        ),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default="INR",
            nullable=False,
        ),
        sa.Column(
            "payment_provider",
            sa.String(length=30),
            server_default="DEMO",
            nullable=False,
        ),
        sa.Column(
            "payment_reference",
            sa.String(length=255),
            nullable=True,
        ),
        sa.Column(
            "status",
            batch_purchase_status,
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column(
            "confirmed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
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
        sa.CheckConstraint(
            "amount_paid >= 0",
            name="ck_batch_purchases_amount_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["course_batches.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "student_id",
            "batch_id",
            name="uq_batch_purchases_student_batch",
        ),
    )

    op.create_index(
        "ix_batch_purchases_student_id",
        "batch_purchases",
        ["student_id"],
    )

    op.create_index(
        "ix_batch_purchases_batch_id",
        "batch_purchases",
        ["batch_id"],
    )

    op.create_index(
        "ix_batch_purchases_status",
        "batch_purchases",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_batch_purchases_status",
        table_name="batch_purchases",
    )
    op.drop_index(
        "ix_batch_purchases_batch_id",
        table_name="batch_purchases",
    )
    op.drop_index(
        "ix_batch_purchases_student_id",
        table_name="batch_purchases",
    )

    op.drop_table("batch_purchases")

    op.drop_index(
        "ix_course_materials_batch_id",
        table_name="course_materials",
    )

    op.drop_constraint(
        "fk_course_materials_batch_id_course_batches",
        "course_materials",
        type_="foreignkey",
    )

    op.drop_column("course_materials", "batch_id")