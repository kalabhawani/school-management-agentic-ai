from datetime import datetime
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


class StudentCourseDetail(StudentCourseCatalogItem):
    exam_thumbnail_url: str | None = None
    exam_banner_url: str | None = None
    created_at: datetime


class StudentDemoMaterial(BaseModel):
    id: UUID
    title: str
    description: str | None = None
    original_filename: str
    content_type: str
    file_size: int
    content_url: str


class StudentCoursePurchaseResponse(BaseModel):
    id: UUID
    batch_id: UUID
    amount_paid: Decimal
    currency: str
    status: str
    confirmed_at: datetime | None = None
