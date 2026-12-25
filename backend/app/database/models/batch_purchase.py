import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class BatchPurchaseStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class BatchPurchase(Base):
    __tablename__ = "batch_purchases"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )

    batch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("course_batches.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Snapshot of the batch price at the time of purchase.
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default="INR",
    )

    # Examples: DEMO, RAZORPAY, STRIPE.
    # The actual payment provider will be selected by the server.
    payment_provider: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="DEMO",
        server_default="DEMO",
    )

    payment_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    status: Mapped[BatchPurchaseStatus] = mapped_column(
        Enum(
            BatchPurchaseStatus,
            name="batch_purchase_status",
            values_callable=lambda enum_class: [
                item.value for item in enum_class
            ],
        ),
        nullable=False,
        default=BatchPurchaseStatus.PENDING,
        server_default=BatchPurchaseStatus.PENDING.value,
    )

    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "batch_id",
            name="uq_batch_purchases_student_batch",
        ),
        CheckConstraint(
            "amount_paid >= 0",
            name="ck_batch_purchases_amount_nonnegative",
        ),
        Index(
            "ix_batch_purchases_student_id",
            "student_id",
        ),
        Index(
            "ix_batch_purchases_batch_id",
            "batch_id",
        ),
        Index(
            "ix_batch_purchases_status",
            "status",
        ),
    )