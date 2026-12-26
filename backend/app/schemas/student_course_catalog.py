from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class StudentCourseCatalogItem(BaseModel):
    id: UUID
    exam_id: UUID
    exam_title: str
    name: str
    description: str
    schedule: str
    duration: str
    price: Decimal
    faculty_id: UUID
    faculty_name: str | None = None
