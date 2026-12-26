from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.course_batch import CourseBatchResponse
from app.schemas.course_material import CourseMaterialResponse


class AdminBatchReviewItem(BaseModel):
    batch: CourseBatchResponse
    course_title: str
    faculty_email: str
    materials: list[CourseMaterialResponse] = Field(default_factory=list)


class AdminBatchApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str | None = Field(default=None, max_length=2000)


class AdminBatchRejectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)


class AdminBatchChangesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str = Field(min_length=1, max_length=2000)


class AdminBatchReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    reviewed_at: datetime
    reviewed_by: UUID
    review_comment: str | None
