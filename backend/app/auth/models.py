"""
Auth models — simple User ORM + Pydantic schemas.
"""
from datetime import datetime
from typing import Optional
from enum import Enum as PyEnum

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum as SAEnum
from pydantic import BaseModel, Field

from app.core.database import Base


class UserRole(str, PyEnum):
    admin = "admin"
    user  = "user"


class UserDB(Base):
    __tablename__ = "users"

    id               = Column(Integer, primary_key=True, index=True)
    email            = Column(String, unique=True, index=True, nullable=False)
    username         = Column(String, unique=True, index=True, nullable=False)
    hashed_password  = Column(String, nullable=False)
    full_name        = Column(String, default="")
    role             = Column(SAEnum(UserRole), default=UserRole.user, nullable=False)
    is_active        = Column(Boolean, default=True)
    created_at       = Column(DateTime, default=datetime.utcnow)
    last_login       = Column(DateTime, nullable=True)


# ── Request schemas ───────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    email:     str = Field(..., min_length=5)
    username:  str = Field(..., min_length=3, max_length=32)
    password:  str = Field(..., min_length=4)
    full_name: str = Field("", max_length=100)
    # Allow self-registering as admin with a secret code
    admin_code: str = Field("", description="Set to 'ADMIN2024' to register as admin")


class UserLogin(BaseModel):
    email:    str
    password: str


class UserOut(BaseModel):
    id:         int
    email:      str
    username:   str
    full_name:  str
    role:       UserRole
    is_active:  bool
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         UserOut


class AdminUserUpdate(BaseModel):
    role:      Optional[UserRole] = None
    is_active: Optional[bool]    = None
    full_name: Optional[str]     = None
