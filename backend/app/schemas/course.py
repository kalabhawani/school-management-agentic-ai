from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1)
    category: str = Field(min_length=2, max_length=100)
    price: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    thumbnail_url: str | None = Field(
        default=None,
        max_length=2048,
    )
    banner_url: str | None = Field(
        default=None,
        max_length=2048,
    )


class CourseUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=200,
    )
    description: str | None = Field(
        default=None,
        min_length=1,
    )
    category: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )
    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    thumbnail_url: str | None = Field(
        default=None,
        max_length=2048,
    )
    banner_url: str | None = Field(
        default=None,
        max_length=2048,
    )


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_by: UUID
    title: str
    description: str
    category: str
    price: Decimal
    thumbnail_url: str | None
    banner_url: str | None
    status: Literal["DRAFT", "PUBLISHED"]
    created_at: datetime
    updated_at: datetime
