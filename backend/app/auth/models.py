from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import UserDB, UserRole


class UserRegister(BaseModel):
    email: str = Field(..., min_length=5)
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8)
    full_name: str = Field("", max_length=100)
    company: str = Field("", max_length=120)
    role_preference: UserRole = UserRole.host
    admin_invite_code: str = ""


class UserLogin(BaseModel):
    email: str
    password: str


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    company: str | None = Field(default=None, max_length=120)
    avatar_url: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    company: str | None = None
    avatar_url: str | None = None
    role: UserRole | str
    is_active: bool
    created_at: datetime
    last_login: datetime | None = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AdminUserUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
    full_name: str | None = Field(default=None, max_length=100)
    company: str | None = Field(default=None, max_length=120)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    severity: str
    category: str
    is_read: bool
    created_at: datetime
