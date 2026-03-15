"""
Pydantic v2 schemas for request/response validation.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ── Enums ────────────────────────────────────────────────────────────────────

class RoomType(str, Enum):
    entire_home = "Entire home/apt"
    private_room = "Private room"
    shared_room = "Shared room"
    hotel_room = "Hotel room"


class City(str, Enum):
    new_york = "New York"
    london = "London"
    paris = "Paris"
    amsterdam = "Amsterdam"
    barcelona = "Barcelona"
    berlin = "Berlin"
    tokyo = "Tokyo"
    sydney = "Sydney"
    toronto = "Toronto"
    los_angeles = "Los Angeles"


# ── Prediction ────────────────────────────────────────────────────────────────

class PredictionRequest(BaseModel):
    city: City
    room_type: RoomType
    bedrooms: float = Field(..., ge=0, le=20)
    bathrooms: float = Field(1.0, ge=0, le=10)
    accommodates: int = Field(..., ge=1, le=20)
    review_score: float = Field(4.5, ge=0, le=5)
    number_of_reviews: int = Field(10, ge=0)
    availability_365: int = Field(180, ge=0, le=365)
    neighbourhood: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    @field_validator("review_score")
    @classmethod
    def validate_review(cls, v):
        if not (0 <= v <= 5):
            raise ValueError("Review score must be between 0 and 5")
        return round(v, 2)


class PredictionResponse(BaseModel):
    predicted_price_usd: float
    predicted_price_local: float
    currency: str
    city: str
    room_type: str
    confidence_interval: dict  # {"low": x, "high": y}
    market_position: str       # "below_market" | "at_market" | "above_market"
    similar_listings_avg: float


# ── Listing ───────────────────────────────────────────────────────────────────

class ListingBase(BaseModel):
    city: str
    neighbourhood: Optional[str] = None
    room_type: str
    property_type: Optional[str] = None
    bedrooms: float
    bathrooms: float = 1.0
    accommodates: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    review_score: float
    number_of_reviews: int
    availability_365: int
    actual_price: float
    currency: str = "USD"


class ListingCreate(ListingBase):
    pass


class ListingOut(ListingBase):
    id: int
    predicted_price: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Analytics / BI ───────────────────────────────────────────────────────────

class CityStats(BaseModel):
    city: str
    avg_price: float
    median_price: float
    min_price: float
    max_price: float
    listing_count: int
    avg_review_score: float
    currency: str


class PriceTrend(BaseModel):
    month: str
    avg_price: float
    city: str


class NeighbourhoodStat(BaseModel):
    neighbourhood: str
    city: str
    avg_price: float
    listing_count: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class RevenueProjection(BaseModel):
    city: str
    occupancy_rate: float
    projected_monthly_revenue: float
    projected_annual_revenue: float
    avg_nightly_price: float


class PriceGapItem(BaseModel):
    city: str
    avg_actual_price: float
    avg_predicted_price: float
    gap_percentage: float
    overpriced_count: int
    underpriced_count: int


class MarketOverview(BaseModel):
    total_listings: int
    cities_covered: int
    avg_global_price: float
    most_expensive_city: str
    most_affordable_city: str
    most_competitive_city: str
    city_stats: List[CityStats]
