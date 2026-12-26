from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.database.models import CourseBatchStatus


class AdminFacultyCourseItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    exam_id: UUID
    exam_title: str
    name: str
    description: str
    schedule: str
    duration: str
    price: Decimal
    status: CourseBatchStatus
    created_at: datetime
    updated_at: datetime
    materials_count: int
