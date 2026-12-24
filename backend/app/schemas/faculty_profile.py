
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database.models.faculty_profile import FacultyProfileStatus


class FacultyProfileCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    qualification: str | None = Field(default=None, max_length=255)
    experience: str | None = Field(default=None, max_length=100)
    specialization: str | None = Field(default=None, max_length=255)
    bio: str | None = None


class FacultyProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    qualification: str | None = Field(default=None, max_length=255)
    experience: str | None = Field(default=None, max_length=100)
    specialization: str | None = Field(default=None, max_length=255)
    bio: str | None = None


class FacultyProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    full_name: str
    phone: str | None
    qualification: str | None
    experience: str | None
    specialization: str | None
    bio: str | None
    status: FacultyProfileStatus
    reviewed_at: datetime | None
    reviewed_by: UUID | None
    review_comment: str | None
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime


class FacultyProfileReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str | None = Field(default=None, max_length=2000)


class FacultyProfileReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: FacultyProfileStatus
    reviewed_at: datetime
    reviewed_by: UUID
    review_comment: str | None
    rejection_reason: str | None
