from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


RecruitmentLevel = Literal["CENTRAL", "STATE"]


class GovernmentExamUpdateWrite(BaseModel):
    title: str = Field(min_length=3, max_length=250)
    authority: str = Field(min_length=2, max_length=200)
    recruitment_level: RecruitmentLevel
    state: str | None = Field(default=None, max_length=100)
    notification_date: date | None = None
    application_start_date: date | None = None
    application_end_date: date | None = None
    fee_payment_last_date: date | None = None
    exam_date: date | None = None
    qualification: str | None = Field(default=None, max_length=200)
    source_url: HttpUrl
    notification_url: HttpUrl | None = None
    application_url: HttpUrl | None = None
    is_published: bool = False
    verified_at: datetime | None = None

    @model_validator(mode="after")
    def validate_recruitment_scope(self):
        if self.recruitment_level == "CENTRAL" and self.state:
            raise ValueError("Central Government updates must not have a state")
        if self.recruitment_level == "STATE" and not self.state:
            raise ValueError("State Government updates require a state")
        if (
            self.application_start_date
            and self.application_end_date
            and self.application_end_date < self.application_start_date
        ):
            raise ValueError("Application end date cannot be before start date")
        return self


class GovernmentExamUpdateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    authority: str
    recruitment_level: RecruitmentLevel
    state: str | None
    notification_date: date | None
    application_start_date: date | None
    application_end_date: date | None
    fee_payment_last_date: date | None
    exam_date: date | None
    qualification: str | None
    source_url: str
    notification_url: str | None
    application_url: str | None
    is_published: bool
    verified_at: datetime | None
    status: str
