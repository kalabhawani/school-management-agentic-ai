
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database.models.course_material import CourseMaterialStatus


class CourseMaterialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    batch_id: UUID | None
    faculty_id: UUID
    title: str
    description: str | None
    original_filename: str
    content_type: str
    file_size: int
    status: CourseMaterialStatus
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    review_comment: str | None
    created_at: datetime
    updated_at: datetime


class CourseMaterialReviewRequest(BaseModel):
    comment: str | None = Field(
        default=None,
        max_length=2000,
    )


class CourseMaterialRejectionRequest(BaseModel):
    reason: str = Field(
        min_length=3,
        max_length=2000,
    )


class CourseMaterialChangesRequest(BaseModel):
    comment: str = Field(
        min_length=3,
        max_length=2000,
    )



class AdminCourseMaterialResponse(CourseMaterialResponse):
    faculty_email: str
    exam_title: str
    course_name: str | None = None
