
from pydantic import BaseModel, EmailStr

from app.schemas.auth import UserResponse


class ReviewerLoginRequest(BaseModel):
    email: EmailStr
    password: str


class ReviewerLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ReviewerRefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
