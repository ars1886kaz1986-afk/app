from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from config import settings


class CsrfSettings(BaseModel):
    secret_key: str = settings.CSRF_KEY


class Csrf(BaseModel):
    csrf_token: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserInfo(BaseModel):
    id: Optional[int] = None
    email: EmailStr

    model_config = {"from_attributes": True}


class VisibilityEnum(str, Enum):
    public = "public"
    followers = "followers"
    private = "private"


class ThreadCreate(BaseModel):
    title: str
    content: str
    visibility: VisibilityEnum = VisibilityEnum.public


class ThreadResponse(BaseModel):
    id: int
    title: str
    content: str
    visibility: VisibilityEnum
    user_id: int
    created_at: datetime
    updated_at: datetime
    user: Optional[UserInfo] = None

    model_config = {"from_attributes": True}


class ThreadUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    visibility: VisibilityEnum | None = None


class PostCreate(BaseModel):
    content: str
    thread_id: int


class PostResponse(BaseModel):
    id: int
    content: str
    user_id: int
    thread_id: int
    user: Optional[UserInfo] = None

    model_config = {"from_attributes": True}


class SuccessMsg(BaseModel):
    status: str = "success"
    message: str


class TokenResponse(BaseModel):
    status: str = "success"
    message: str = "Token generated successfully"
    access_token: str
    token_type: str = "Bearer"


class RefreshTokenCreate(BaseModel):
    token: str
    user_id: int
    expires_at: datetime


class RefreshTokenOut(BaseModel):
    token: str
    expires_at: datetime

    model_config = {"from_attributes": True}
