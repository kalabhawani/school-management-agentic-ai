from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database.models import CourseBatchStatus


class CourseBatchCreate(BaseModel):
    course_id: UUID
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=1)
    schedule: str = Field(min_length=1)
    duration: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(default=Decimal("0.00"), ge=0)


class CourseBatchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    schedule: str | None = None
    duration: str | None = Field(default=None, max_length=100)
    price: Decimal | None = Field(default=None, ge=0)


class CourseBatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    faculty_id: UUID
    name: str
    description: str
    schedule: str
    duration: str
    price: Decimal
    status: CourseBatchStatus
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    review_comment: str | None
    created_at: datetime
    updated_at: datetime