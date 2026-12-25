from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import UserResponse
from app.schemas.faculty_profile import FacultyProfileResponse


class FacultyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)

    def normalized_email(self) -> str:
        return self.email.strip().lower()


class FacultyCreateResponse(UserResponse):
    pass


class FacultyDirectoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    faculty_id: UUID
    faculty_email: str
    account_created_at: datetime
    account_is_active: bool
    profile_status: str
    profile: FacultyProfileResponse | None = None


class FacultyDirectoryResponse(BaseModel):
    total_faculty: int
    not_submitted: int
    draft: int
    pending: int
    approved: int
    changes_requested: int
    rejected: int
    items: list[FacultyDirectoryItem]