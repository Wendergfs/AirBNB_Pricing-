"""
/api/v1/tunisia  — Tunisia-specific price prediction & analytics
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.ml.tunisia.predictor import (
    tunisia_predictor, TUNISIA_CITIES, TUNISIA_PROP_TYPES,
    TUNISIA_SEASONS, TUNISIA_AMENITIES,
)
from app.core.database import get_db, PredictionLog
from sqlalchemy.orm import Session

router = APIRouter(prefix="/tunisia", tags=["Tunisia"])


# ── Schemas ────────────────────────────────────────────────────────────────────
class TunisiaPredictRequest(BaseModel):
    city:           str   = Field(..., description="Tunisian city")
    property_type:  str   = Field("Apartment")
    season:         str   = Field("Medium", description="High / Medium / Low")
    rooms:          int   = Field(2, ge=1, le=10)
    rating:         float = Field(4.0, ge=0, le=5)
    reviews:        int   = Field(20, ge=0)
    occupancy_rate: float = Field(0.54, ge=0.0, le=1.0)
    amenities:      List[str] = Field(default_factory=list)


class TunisiaPredictResponse(BaseModel):
    predicted_price_tnd:   float
    predicted_price_usd:   float
    currency:              str
    city:                  str
    property_type:         str
    season:                str
    confidence_interval:   dict
    market_position:       str
    market_avg_tnd:        float
    estimated_monthly_revenue_tnd: float


# ── Routes ─────────────────────────────────────────────────────────────────────
@router.post("/predict", response_model=TunisiaPredictResponse)
def predict_tunisia(
    payload: TunisiaPredictRequest,
    db: Session = Depends(get_db),
):
    """Predict optimal nightly price for a Tunisian Airbnb listing (in TND)."""
    result = tunisia_predictor.predict(payload.model_dump())

    # Log it
    db.add(PredictionLog(
        city=payload.city,
        room_type=payload.property_type,
        bedrooms=float(payload.rooms),
        review_score=payload.rating,
        predicted_price=result["predicted_price_tnd"],
    ))
    db.commit()

    return TunisiaPredictResponse(**result)


@router.get("/cities")
def get_cities():
    """List all supported Tunisian cities."""
    return [{"city": c, "currency": "TND"} for c in TUNISIA_CITIES]


@router.get("/property-types")
def get_property_types():
    return TUNISIA_PROP_TYPES


@router.get("/seasons")
def get_seasons():
    return TUNISIA_SEASONS


@router.get("/amenities")
def get_amenities():
    return TUNISIA_AMENITIES


@router.get("/city-stats")
def city_stats():
    """Per-city pricing & occupancy statistics from real dataset."""
    return tunisia_predictor.get_city_stats()


@router.get("/season-analysis")
def season_analysis():
    """Price and occupancy breakdown by season (High/Medium/Low)."""
    return tunisia_predictor.get_season_analysis()


@router.get("/amenity-impact")
def amenity_impact():
    """How each amenity affects price — sorted by premium %."""
    return tunisia_predictor.get_amenity_impact()


@router.get("/market-overview")
def market_overview():
    """Full Tunisia market overview."""
    stats = tunisia_predictor.get_city_stats()
    if not stats:
        return {"error": "Dataset not available"}
    prices     = [s["avg_price"] for s in stats]
    top_city   = max(stats, key=lambda x: x["avg_price"])["city"]
    cheap_city = min(stats, key=lambda x: x["avg_price"])["city"]
    best_rev   = max(stats, key=lambda x: x["avg_monthly_revenue"])["city"]
    return {
        "total_listings":        sum(s["listing_count"] for s in stats),
        "cities_covered":        len(stats),
        "avg_national_price_tnd": round(sum(prices) / len(prices), 2),
        "most_expensive_city":   top_city,
        "most_affordable_city":  cheap_city,
        "highest_revenue_city":  best_rev,
        "currency":              "TND",
        "city_stats":            stats,
    }
