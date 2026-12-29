from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.core.student_security import get_current_student
from app.database.connection import get_db
from app.database.models import GovernmentExamUpdate, Student
from app.schemas.government_exam_update import GovernmentExamUpdateResponse

router = APIRouter(prefix="/api/student/exam-updates", tags=["Student Exam Updates"])


def _status(item: GovernmentExamUpdate, today: date) -> str:
    if item.application_start_date is None or item.application_end_date is None:
        return "DATES_AWAITED"
    if today < item.application_start_date:
        return "UPCOMING"
    if today <= item.application_end_date:
        return "APPLICATION_OPEN"
    return "APPLICATION_CLOSED"


def _response(item: GovernmentExamUpdate, today: date) -> GovernmentExamUpdateResponse:
    return GovernmentExamUpdateResponse(
        id=item.id,
        title=item.title,
        authority=item.authority,
        recruitment_level=item.recruitment_level,
        state=item.state,
        notification_date=item.notification_date,
        application_start_date=item.application_start_date,
        application_end_date=item.application_end_date,
        fee_payment_last_date=item.fee_payment_last_date,
        exam_date=item.exam_date,
        qualification=item.qualification,
        source_url=item.source_url,
        notification_url=item.notification_url,
        application_url=item.application_url,
        is_published=item.is_published,
        verified_at=item.verified_at,
        status=_status(item, today),
    )


@router.get("", response_model=list[GovernmentExamUpdateResponse])
def list_student_exam_updates(
    state: str | None = Query(default=None, min_length=2, max_length=100),
    status_filter: Literal["ALL", "UPCOMING", "APPLICATION_OPEN", "APPLICATION_CLOSED", "DATES_AWAITED"] = Query(default="ALL", alias="status"),
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    query = db.query(GovernmentExamUpdate).filter(
        GovernmentExamUpdate.is_published.is_(True),
        or_(
            GovernmentExamUpdate.recruitment_level == "CENTRAL",
            and_(
                GovernmentExamUpdate.recruitment_level == "STATE",
                GovernmentExamUpdate.state.ilike(state) if state else False,
            ),
        ),
    )
    rows = query.order_by(
        GovernmentExamUpdate.application_end_date.is_(None),
        GovernmentExamUpdate.application_end_date.asc(),
        GovernmentExamUpdate.notification_date.desc(),
    ).all()
    today = date.today()
    result = [_response(item, today) for item in rows]
    if status_filter != "ALL":
        result = [item for item in result if item.status == status_filter]
    return result
