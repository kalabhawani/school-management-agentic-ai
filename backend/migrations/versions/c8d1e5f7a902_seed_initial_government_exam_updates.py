"""Seed initial verified Central and Rajasthan government exam updates.

Revision ID: c8d1e5f7a902
Revises: b7c9d2e4f610
"""

from collections.abc import Sequence
from datetime import date, datetime, timezone
import uuid

from alembic import op
import sqlalchemy as sa

revision: str = "c8d1e5f7a902"
down_revision: str | Sequence[str] | None = "b7c9d2e4f610"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VERIFIED_AT = datetime(2026, 12, 29, tzinfo=timezone.utc)

UPDATES = [
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000001"),
        "title": "Combined Defence Services Examination (I), 2027",
        "authority": "Union Public Service Commission (UPSC)",
        "recruitment_level": "CENTRAL", "state": None,
        "notification_date": date(2026, 12, 2),
        "application_start_date": date(2026, 12, 2),
        "application_end_date": date(2026, 12, 22),
        "fee_payment_last_date": None, "exam_date": date(2027, 4, 11),
        "qualification": "Refer to the official UPSC examination notice for eligibility.",
        "source_url": "https://www.upsc.gov.in/exam-notification/",
        "notification_url": "https://upsc.gov.in/uploads/2026/09/Notif-CDSE-I-27-Engl-02122027.pdf",
        "application_url": "https://upsconline.nic.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000002"),
        "title": "National Defence Academy and Naval Academy Examination (I), 2027",
        "authority": "Union Public Service Commission (UPSC)",
        "recruitment_level": "CENTRAL", "state": None,
        "notification_date": date(2026, 12, 2),
        "application_start_date": date(2026, 12, 2),
        "application_end_date": date(2026, 12, 22),
        "fee_payment_last_date": None, "exam_date": date(2027, 4, 11),
        "qualification": "Refer to the official UPSC examination notice for eligibility.",
        "source_url": "https://www.upsc.gov.in/exam-notification/",
        "notification_url": None, "application_url": "https://upsconline.nic.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000003"),
        "title": "Civil Services (Preliminary) Examination, 2027",
        "authority": "Union Public Service Commission (UPSC)",
        "recruitment_level": "CENTRAL", "state": None,
        "notification_date": date(2027, 1, 13),
        "application_start_date": date(2027, 1, 13),
        "application_end_date": date(2027, 2, 2),
        "fee_payment_last_date": None, "exam_date": date(2027, 5, 23),
        "qualification": "Provisional calendar schedule; eligibility is in the detailed notification.",
        "source_url": "https://www.upsc.gov.in/examination-calendar/",
        "notification_url": None, "application_url": "https://upsconline.nic.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000004"),
        "title": "Indian Forest Service (Preliminary) Examination, 2027",
        "authority": "Union Public Service Commission (UPSC)",
        "recruitment_level": "CENTRAL", "state": None,
        "notification_date": date(2027, 1, 13),
        "application_start_date": date(2027, 1, 13),
        "application_end_date": date(2027, 2, 2),
        "fee_payment_last_date": None, "exam_date": date(2027, 5, 23),
        "qualification": "Preliminary examination through Civil Services (Preliminary); refer to detailed notice.",
        "source_url": "https://www.upsc.gov.in/examination-calendar/",
        "notification_url": None, "application_url": "https://upsconline.nic.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000005"),
        "title": "Indian Economic Service – Indian Statistical Service Examination, 2027",
        "authority": "Union Public Service Commission (UPSC)",
        "recruitment_level": "CENTRAL", "state": None,
        "notification_date": date(2027, 2, 10),
        "application_start_date": date(2027, 2, 10),
        "application_end_date": date(2027, 3, 2),
        "fee_payment_last_date": None, "exam_date": date(2027, 6, 18),
        "qualification": "Refer to the official UPSC examination notice for eligibility.",
        "source_url": "https://www.upsc.gov.in/examination-calendar/",
        "notification_url": None, "application_url": "https://upsconline.nic.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000006"),
        "title": "Common Eligibility Test (Graduation Level), 2026",
        "authority": "Rajasthan Staff Selection Board (RSSB)",
        "recruitment_level": "STATE", "state": "Rajasthan",
        "notification_date": date(2026, 7, 1),
        "application_start_date": None, "application_end_date": None,
        "fee_payment_last_date": None, "exam_date": date(2027, 1, 16),
        "qualification": "Exam is scheduled for 16–18 January 2027; application window is not repeated here.",
        "source_url": "https://rssb.rajasthan.gov.in/",
        "notification_url": None, "application_url": "https://recruitment.rajasthan.gov.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000007"),
        "title": "Laboratory Attendant Direct Recruitment Examination, 2025",
        "authority": "Rajasthan Staff Selection Board (RSSB)",
        "recruitment_level": "STATE", "state": "Rajasthan",
        "notification_date": date(2025, 7, 10),
        "application_start_date": date(2025, 7, 11),
        "application_end_date": date(2025, 8, 9),
        "fee_payment_last_date": None, "exam_date": date(2027, 1, 25),
        "qualification": "Secondary (Class 10) pass; refer to the RSSB advertisement for full eligibility.",
        "source_url": "https://rssb.rajasthan.gov.in/",
        "notification_url": None, "application_url": "https://recruitment.rajasthan.gov.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
    {
        "id": uuid.UUID("c8d1e5f7-a902-4c01-9000-000000000008"),
        "title": "Junior Engineer Combined Direct Recruitment, 2026",
        "authority": "Rajasthan Staff Selection Board (RSSB)",
        "recruitment_level": "STATE", "state": "Rajasthan",
        "notification_date": date(2026, 8, 15),
        "application_start_date": date(2026, 11, 18),
        "application_end_date": date(2026, 12, 17),
        "fee_payment_last_date": None, "exam_date": date(2027, 2, 3),
        "qualification": "Exam scheduled 3–5 February 2027; degree/diploma eligibility depends on engineering branch and post.",
        "source_url": "https://rssb.rajasthan.gov.in/",
        "notification_url": None, "application_url": "https://recruitment.rajasthan.gov.in/",
        "is_published": True, "verified_at": VERIFIED_AT,
    },
]


def upgrade() -> None:
    updates = sa.table(
        "government_exam_updates",
        sa.column("id", sa.Uuid()), sa.column("title", sa.String()),
        sa.column("authority", sa.String()), sa.column("recruitment_level", sa.String()),
        sa.column("state", sa.String()), sa.column("notification_date", sa.Date()),
        sa.column("application_start_date", sa.Date()), sa.column("application_end_date", sa.Date()),
        sa.column("fee_payment_last_date", sa.Date()), sa.column("exam_date", sa.Date()),
        sa.column("qualification", sa.String()), sa.column("source_url", sa.String()),
        sa.column("notification_url", sa.String()), sa.column("application_url", sa.String()),
        sa.column("is_published", sa.Boolean()), sa.column("verified_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(updates, UPDATES)


def downgrade() -> None:
    ids = [row["id"] for row in UPDATES]
    op.execute(
        sa.text("DELETE FROM government_exam_updates WHERE id = ANY(:ids)").bindparams(
            sa.bindparam("ids", value=ids, type_=sa.ARRAY(sa.Uuid()))
        )
    )
