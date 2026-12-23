from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.course import CourseResponse


class StudentEnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    course_id: UUID
    status: Literal["ACTIVE", "CANCELLED"]
    created_at: datetime
    updated_at: datetime
    course: CourseResponse


class StudentCourseResponse(CourseResponse):
    pass