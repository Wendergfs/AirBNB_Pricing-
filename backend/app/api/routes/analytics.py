"""
/api/v1/analytics  — BI Dashboard endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services import analytics
from app.models.schemas import (
    MarketOverview, CityStats, PriceTrend,
    NeighbourhoodStat, RevenueProjection, PriceGapItem,
)
from typing import List

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=MarketOverview)
def market_overview(db: Session = Depends(get_db)):
    """Global market overview KPIs."""
    return analytics.get_market_overview(db)


@router.get("/city-stats", response_model=List[CityStats])
def city_stats(db: Session = Depends(get_db)):
    """Per-city pricing statistics."""
    return analytics.get_city_stats(db)


@router.get("/price-trends", response_model=List[PriceTrend])
def price_trends(
    city: Optional[str] = Query(None, description="Filter by city name"),
):
    """Monthly price trends (last 12 months)."""
    return analytics.get_price_trends(city)


@router.get("/neighbourhoods", response_model=List[NeighbourhoodStat])
def neighbourhood_stats(
    city: str = Query(..., description="City name"),
):
    """Per-neighbourhood pricing stats for geographic heatmap."""
    return analytics.get_neighbourhood_stats(city)


@router.get("/revenue-projections", response_model=List[RevenueProjection])
def revenue_projections(
    occupancy_rate: float = Query(0.70, ge=0.0, le=1.0),
):
    """Projected monthly & annual revenue per city."""
    return analytics.get_revenue_projections(occupancy_rate)


@router.get("/price-gap", response_model=List[PriceGapItem])
def price_gap(db: Session = Depends(get_db)):
    """Actual vs AI-predicted price gap analysis per city."""
    return analytics.get_price_gap_analysis(db)
