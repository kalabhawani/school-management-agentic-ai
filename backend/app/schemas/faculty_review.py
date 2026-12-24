
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.faculty_profile import FacultyProfileResponse


class FacultyProfileApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str | None = Field(default=None, max_length=2000)


class FacultyProfileChangesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str = Field(min_length=1, max_length=2000)


class FacultyProfileRejectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)


class FacultyProfileReviewItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    faculty_email: str
    profile: FacultyProfileResponse
