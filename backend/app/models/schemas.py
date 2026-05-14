from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from app.models.domain import NotificationSeverity, UserRole


class PricingRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    city: str
    country: str = "United States"
    zone: str | None = None
    property_type: str = "Apartment"
    room_type: str = "Entire home/apt"
    bedrooms: float = Field(..., ge=0, le=20)
    bathrooms: float = Field(1.0, ge=0, le=10)
    beds: int = Field(1, ge=1, le=20)
    guests: int = Field(..., ge=1, le=20, validation_alias=AliasChoices("guests", "accommodates"))
    minimum_nights: int = Field(2, ge=1, le=365)
    review_score: float = Field(4.6, ge=0, le=5)
    review_count: int = Field(20, ge=0, validation_alias=AliasChoices("review_count", "number_of_reviews"))
    availability_365: int = Field(220, ge=0, le=365)
    base_occupancy_rate: float = Field(0.68, ge=0.1, le=0.95)
    season: str = "shoulder"
    amenities: list[str] = Field(default_factory=list)
    latitude: float | None = None
    longitude: float | None = None
    neighbourhood: str | None = Field(default=None, validation_alias=AliasChoices("neighbourhood", "zone"))
    superhost: bool = False
    instant_book: bool = False
    property_id: int | None = None

    @field_validator("season")
    @classmethod
    def normalize_season(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("amenities")
    @classmethod
    def normalize_amenities(cls, value: list[str]) -> list[str]:
        return sorted({item.strip() for item in value if item and item.strip()})


class ConfidenceInterval(BaseModel):
    low: float
    high: float


class MarketComparison(BaseModel):
    average_price: float
    percentile_25: float
    percentile_75: float
    percentile_90: float
    market_percentile: float
    market_position: str
    similar_listings_avg: float


class RevenueEstimate(BaseModel):
    occupancy_rate: float
    nightly_price: float
    projected_monthly_revenue: float
    projected_annual_revenue: float
    revpar: float


class DynamicPricing(BaseModel):
    recommended_price: float
    min_price: float
    max_price: float
    weekend_price: float
    peak_season_price: float
    off_season_price: float
    strategy_note: str


class ExplanationFactor(BaseModel):
    feature: str
    impact: float
    direction: str
    narrative: str


class ExplainabilityPayload(BaseModel):
    method: str
    summary: str
    top_positive: list[ExplanationFactor]
    top_negative: list[ExplanationFactor]


class RecommendationItem(BaseModel):
    title: str
    impact: str
    action: str


class ForecastPoint(BaseModel):
    period: str
    expected_price: float
    demand_index: float


class PricingResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    prediction_id: int | None = None
    predicted_price_usd: float
    predicted_price_local: float
    currency: str
    city: str
    room_type: str
    property_type: str
    confidence_interval: ConfidenceInterval
    market_position: str
    similar_listings_avg: float
    market_comparison: MarketComparison
    competitiveness_score: float
    revenue_estimate: RevenueEstimate
    dynamic_pricing: DynamicPricing
    explanation: ExplainabilityPayload
    recommendations: list[RecommendationItem]
    forecast: list[ForecastPoint]
    occupancy_rate: float
    model_version: str


class SimulationScenarioInput(BaseModel):
    name: str
    overrides: dict[str, Any]


class SimulationScenarioResult(BaseModel):
    name: str
    price_delta: float
    revenue_delta: float
    result: PricingResponse


class SimulationResponse(BaseModel):
    baseline: PricingResponse
    scenarios: list[SimulationScenarioResult]


class SimulationRequest(BaseModel):
    baseline: PricingRequest
    scenarios: list[SimulationScenarioInput]


class PropertyBase(BaseModel):
    title: str
    description: str | None = None
    image_url: str | None = None
    city: str
    country: str = "United States"
    zone: str | None = None
    address: str | None = None
    property_type: str = "Apartment"
    room_type: str = "Entire home/apt"
    bedrooms: float = Field(..., ge=0, le=20)
    bathrooms: float = Field(1.0, ge=0, le=10)
    beds: int = Field(1, ge=1, le=20)
    guests: int = Field(..., ge=1, le=20)
    minimum_nights: int = Field(2, ge=1, le=365)
    base_occupancy_rate: float = Field(0.68, ge=0.1, le=0.95)
    latitude: float | None = None
    longitude: float | None = None
    review_score: float = Field(4.6, ge=0, le=5)
    review_count: int = Field(20, ge=0)
    availability_365: int = Field(220, ge=0, le=365)
    amenities: list[str] = Field(default_factory=list)
    is_superhost: bool = False
    instant_book: bool = False

    @field_validator("amenities")
    @classmethod
    def normalize_property_amenities(cls, value: list[str]) -> list[str]:
        return sorted({item.strip() for item in value if item and item.strip()})


class PropertyCreate(PropertyBase):
    pass


class PropertyUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    image_url: str | None = None
    city: str | None = None
    country: str | None = None
    zone: str | None = None
    address: str | None = None
    property_type: str | None = None
    room_type: str | None = None
    bedrooms: float | None = Field(default=None, ge=0, le=20)
    bathrooms: float | None = Field(default=None, ge=0, le=10)
    beds: int | None = Field(default=None, ge=1, le=20)
    guests: int | None = Field(default=None, ge=1, le=20)
    minimum_nights: int | None = Field(default=None, ge=1, le=365)
    base_occupancy_rate: float | None = Field(default=None, ge=0.1, le=0.95)
    latitude: float | None = None
    longitude: float | None = None
    review_score: float | None = Field(default=None, ge=0, le=5)
    review_count: int | None = Field(default=None, ge=0)
    availability_365: int | None = Field(default=None, ge=0, le=365)
    amenities: list[str] | None = None
    is_superhost: bool | None = None
    instant_book: bool | None = None
    is_active: bool | None = None


class PropertyOut(PropertyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

class KpiCard(BaseModel):
    label: str
    value: float | int | str
    delta: float
    trend: str
    helper: str
    format: str


class PriceDistributionPoint(BaseModel):
    bucket: str
    count: int


class TrendPoint(BaseModel):
    period: str
    price: float
    occupancy: float
    revenue: float


class MapPoint(BaseModel):
    id: str
    title: str
    city: str
    zone: str
    latitude: float
    longitude: float
    avg_price: float
    predicted_price: float
    occupancy_rate: float
    revenue_potential: float
    competitiveness_score: float


class ZoneInsight(BaseModel):
    zone: str
    city: str
    avg_price: float
    occupancy_rate: float
    roi_score: float
    demand_index: float
    supply_index: float


class PropertyPerformance(BaseModel):
    property_id: int
    title: str
    city: str
    zone: str | None
    recommended_price: float
    occupancy_rate: float
    monthly_revenue: float
    market_position: str


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    severity: NotificationSeverity
    category: str
    is_read: bool
    created_at: datetime

class DashboardResponse(BaseModel):
    role: UserRole | str
    headline: str
    kpis: list[KpiCard]
    price_distribution: list[PriceDistributionPoint]
    trend_series: list[TrendPoint]
    market_map: list[MapPoint]
    zone_comparison: list[ZoneInsight]
    notifications: list[NotificationOut]
    top_recommendations: list[RecommendationItem]
    property_performance: list[PropertyPerformance] = Field(default_factory=list)
    investment_opportunities: list[ZoneInsight] = Field(default_factory=list)


class PredictionHistoryItem(BaseModel):
    id: int
    city: str
    zone: str | None
    property_type: str
    room_type: str
    predicted_price: float
    occupancy_rate: float
    revenue_estimate: float
    competitiveness_score: float
    created_at: datetime


class AdminUserSummary(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    role: UserRole | str
    is_active: bool
    created_at: datetime
    properties_count: int
    predictions_count: int


class SystemMetric(BaseModel):
    name: str
    value: str
    status: str


class AdminOverviewResponse(BaseModel):
    kpis: list[KpiCard]
    users: list[AdminUserSummary]
    recent_predictions: list[PredictionHistoryItem]
    system_metrics: list[SystemMetric]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    property_id: int | None = None
    prediction_id: int | None = None
    language: str | None = None
    image_data: str | None = None
    image_mime: str | None = None
    image_name: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    insights: list[str]
    sources: list[dict[str, Any]]
    turn: int
    intent: str | None = None
    generator: str | None = None  # "llm", "rules", or "policy"
    role: str | None = None  # guest | host | investor | admin (chat persona)


class ChatbotSuggestion(BaseModel):
    category: str
    question: str


class ChatSuggestionsResponse(BaseModel):
    active_role: str
    by_role: dict[str, list[ChatbotSuggestion]]
    prompts_for_you: list[ChatbotSuggestion]


class ReferenceOption(BaseModel):
    label: str
    value: str


class MarketReference(BaseModel):
    city: str
    country: str
    currency: str
    average_price: float
    default_occupancy_rate: float
    zones: list[ReferenceOption]


class ReferenceDataResponse(BaseModel):
    markets: list[MarketReference]
    property_types: list[ReferenceOption]
    room_types: list[ReferenceOption]
    amenities: list[ReferenceOption]
