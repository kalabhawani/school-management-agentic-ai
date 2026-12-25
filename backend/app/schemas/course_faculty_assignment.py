
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CourseFacultyAssignmentCreate(BaseModel):
    faculty_id: UUID


class CourseFacultyAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    faculty_id: UUID
    faculty_email: str
    assigned_by: UUID
    created_at: datetime
