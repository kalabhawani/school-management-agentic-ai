from pydantic import BaseModel, EmailStr

from app.schemas.auth import UserResponse


class FacultyLoginRequest(BaseModel):
    email: EmailStr
    password: str


class FacultyLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    faculty: UserResponse


class FacultyRefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"