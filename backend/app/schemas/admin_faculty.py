from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import UserResponse


class FacultyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)

    def normalized_email(self) -> str:
        return self.email.strip().lower()


class FacultyCreateResponse(UserResponse):
    pass