from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, Boolean, DateTime, Enum as SQLEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(str, Enum):
    user = "user"  # legacy DB values; permissions match host
    host = "host"
    investor = "investor"
    admin = "admin"


class NotificationSeverity(str, Enum):
    info = "info"
    warning = "warning"
    critical = "critical"


class UserDB(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), default="")
    company: Mapped[str | None] = mapped_column(String(120), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(512))
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.host, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    properties: Mapped[list["PropertyDB"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    predictions: Mapped[list["PredictionLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notifications: Mapped[list["NotificationDB"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class PropertyDB(Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str] = mapped_column(String(80), index=True)
    country: Mapped[str] = mapped_column(String(80), default="United States")
    zone: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    property_type: Mapped[str] = mapped_column(String(80), default="Apartment")
    room_type: Mapped[str] = mapped_column(String(80), default="Entire home/apt")
    bedrooms: Mapped[float] = mapped_column(Float, default=1.0)
    bathrooms: Mapped[float] = mapped_column(Float, default=1.0)
    beds: Mapped[int] = mapped_column(Integer, default=1)
    guests: Mapped[int] = mapped_column(Integer, default=2)
    minimum_nights: Mapped[int] = mapped_column(Integer, default=2)
    base_occupancy_rate: Mapped[float] = mapped_column(Float, default=0.68)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    review_score: Mapped[float] = mapped_column(Float, default=4.6)
    review_count: Mapped[int] = mapped_column(Integer, default=20)
    availability_365: Mapped[int] = mapped_column(Integer, default=220)
    amenities: Mapped[list[str]] = mapped_column(JSON, default=list)
    is_superhost: Mapped[bool] = mapped_column(Boolean, default=False)
    instant_book: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner: Mapped[UserDB] = relationship(back_populates="properties")
    predictions: Mapped[list["PredictionLog"]] = relationship(back_populates="property")


class PredictionLog(Base):
    __tablename__ = "prediction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    property_id: Mapped[int | None] = mapped_column(ForeignKey("properties.id"), nullable=True, index=True)
    city: Mapped[str] = mapped_column(String(80), index=True)
    zone: Mapped[str | None] = mapped_column(String(120), nullable=True)
    property_type: Mapped[str] = mapped_column(String(80))
    room_type: Mapped[str] = mapped_column(String(80))
    currency: Mapped[str] = mapped_column(String(12), default="USD")
    predicted_price: Mapped[float] = mapped_column(Float)
    confidence_low: Mapped[float] = mapped_column(Float)
    confidence_high: Mapped[float] = mapped_column(Float)
    occupancy_rate: Mapped[float] = mapped_column(Float)
    revenue_estimate: Mapped[float] = mapped_column(Float)
    competitiveness_score: Mapped[float] = mapped_column(Float)
    request_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    response_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    user: Mapped[UserDB | None] = relationship(back_populates="predictions")
    property: Mapped[PropertyDB | None] = relationship(back_populates="predictions")


class NotificationDB(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[NotificationSeverity] = mapped_column(SQLEnum(NotificationSeverity), default=NotificationSeverity.info)
    category: Mapped[str] = mapped_column(String(80), default="general")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    user: Mapped[UserDB] = relationship(back_populates="notifications")
