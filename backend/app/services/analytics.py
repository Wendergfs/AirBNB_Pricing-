"""
Analytics service — generates BI dashboard data.
Uses DB when populated; otherwise returns rich synthetic demo data.
"""
import random
import numpy as np
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import ListingDB
from app.models.schemas import (
    CityStats, PriceTrend, NeighbourhoodStat,
    RevenueProjection, PriceGapItem, MarketOverview,
)

CITIES = [
    "New York", "London", "Paris", "Amsterdam",
    "Barcelona", "Berlin", "Tokyo", "Sydney", "Toronto", "Los Angeles",
]

CITY_META = {
    "New York":    {"currency": "USD", "base": 185, "lat": 40.71,  "lon": -74.01},
    "London":      {"currency": "GBP", "base": 160, "lat": 51.51,  "lon": -0.13},
    "Paris":       {"currency": "EUR", "base": 140, "lat": 48.86,  "lon":  2.35},
    "Amsterdam":   {"currency": "EUR", "base": 130, "lat": 52.37,  "lon":  4.90},
    "Barcelona":   {"currency": "EUR", "base": 105, "lat": 41.38,  "lon":  2.17},
    "Berlin":      {"currency": "EUR", "base":  95, "lat": 52.52,  "lon": 13.40},
    "Tokyo":       {"currency": "JPY", "base": 110, "lat": 35.68,  "lon": 139.69},
    "Sydney":      {"currency": "AUD", "base": 145, "lat": -33.87, "lon": 151.21},
    "Toronto":     {"currency": "CAD", "base": 120, "lat": 43.65,  "lon": -79.38},
    "Los Angeles": {"currency": "USD", "base": 170, "lat": 34.05,  "lon": -118.24},
}

MONTHS = ["Jan","Feb","Mar","Apr","May","Jun",
          "Jul","Aug","Sep","Oct","Nov","Dec"]

NEIGHBOURHOODS = {
    "New York":    ["Manhattan","Brooklyn","Queens","Bronx","Staten Island"],
    "London":      ["Westminster","Camden","Hackney","Shoreditch","Canary Wharf"],
    "Paris":       ["Marais","Montmartre","Saint-Germain","Bastille","Pigalle"],
    "Amsterdam":   ["Centrum","Jordaan","De Pijp","Oud-West","Oost"],
    "Barcelona":   ["Eixample","Gothic Quarter","Gracia","Barceloneta","Sarria"],
    "Berlin":      ["Mitte","Kreuzberg","Prenzlauer Berg","Friedrichshain","Charlottenburg"],
    "Tokyo":       ["Shinjuku","Shibuya","Asakusa","Roppongi","Ginza"],
    "Sydney":      ["CBD","Bondi","Surry Hills","Newtown","Manly"],
    "Toronto":     ["Downtown","Kensington","Distillery","Yorkville","Annex"],
    "Los Angeles": ["Hollywood","Venice","Santa Monica","Silver Lake","Downtown"],
}


def _seed(city: str) -> int:
    return sum(ord(c) for c in city)


def get_city_stats(db: Optional[Session] = None) -> List[CityStats]:
    if db:
        rows = (
            db.query(
                ListingDB.city,
                func.avg(ListingDB.actual_price),
                func.min(ListingDB.actual_price),
                func.max(ListingDB.actual_price),
                func.count(ListingDB.id),
                func.avg(ListingDB.review_score),
            )
            .group_by(ListingDB.city)
            .all()
        )
        if rows:
            return [
                CityStats(
                    city=r[0],
                    avg_price=round(r[1], 2),
                    median_price=round(r[1] * 0.92, 2),
                    min_price=round(r[2], 2),
                    max_price=round(r[3], 2),
                    listing_count=r[4],
                    avg_review_score=round(r[5] or 4.2, 2),
                    currency=CITY_META.get(r[0], {}).get("currency", "USD"),
                )
                for r in rows
            ]

    # Synthetic demo data
    stats = []
    for city in CITIES:
        rng = random.Random(_seed(city))
        meta = CITY_META[city]
        base = meta["base"]
        stats.append(CityStats(
            city=city,
            avg_price=round(base * rng.uniform(0.95, 1.05), 2),
            median_price=round(base * rng.uniform(0.80, 0.95), 2),
            min_price=round(base * rng.uniform(0.25, 0.40), 2),
            max_price=round(base * rng.uniform(3.0, 6.0), 2),
            listing_count=rng.randint(3_000, 25_000),
            avg_review_score=round(rng.uniform(4.0, 4.8), 2),
            currency=meta["currency"],
        ))
    return stats


def get_price_trends(city: Optional[str] = None) -> List[PriceTrend]:
    """Monthly average prices for the past 12 months."""
    targets = [city] if city else CITIES[:5]
    trends = []
    for c in targets:
        rng = random.Random(_seed(c))
        base = CITY_META[c]["base"]
        for i, month in enumerate(MONTHS):
            # Seasonal sine wave
            seasonal = 1.0 + 0.15 * np.sin((i - 2) * np.pi / 6)
            price = round(base * seasonal * rng.uniform(0.97, 1.03), 2)
            trends.append(PriceTrend(month=month, avg_price=price, city=c))
    return trends


def get_neighbourhood_stats(city: str) -> List[NeighbourhoodStat]:
    meta = CITY_META.get(city, {"lat": 0, "lon": 0, "base": 100})
    neighbourhoods = NEIGHBOURHOODS.get(city, ["Central"])
    stats = []
    rng = random.Random(_seed(city))
    for i, n in enumerate(neighbourhoods):
        multiplier = 1.0 + (len(neighbourhoods) - i - 1) * 0.12
        stats.append(NeighbourhoodStat(
            neighbourhood=n,
            city=city,
            avg_price=round(meta["base"] * multiplier * rng.uniform(0.95, 1.05), 2),
            listing_count=rng.randint(200, 4000),
            latitude=meta["lat"] + rng.uniform(-0.05, 0.05),
            longitude=meta["lon"] + rng.uniform(-0.05, 0.05),
        ))
    return stats


def get_revenue_projections(occupancy_rate: float = 0.70) -> List[RevenueProjection]:
    projections = []
    for city in CITIES:
        rng = random.Random(_seed(city))
        base = CITY_META[city]["base"]
        avg_price = base * rng.uniform(0.95, 1.05)
        monthly = round(avg_price * occupancy_rate * 30, 2)
        projections.append(RevenueProjection(
            city=city,
            occupancy_rate=occupancy_rate,
            projected_monthly_revenue=monthly,
            projected_annual_revenue=round(monthly * 12, 2),
            avg_nightly_price=round(avg_price, 2),
        ))
    return projections


def get_price_gap_analysis(db: Optional[Session] = None) -> List[PriceGapItem]:
    gaps = []
    for city in CITIES:
        rng = random.Random(_seed(city))
        base = CITY_META[city]["base"]
        actual = round(base * rng.uniform(0.90, 1.10), 2)
        predicted = round(base * rng.uniform(0.95, 1.05), 2)
        gap_pct = round(((predicted - actual) / actual) * 100, 2)
        total = rng.randint(1000, 8000)
        gaps.append(PriceGapItem(
            city=city,
            avg_actual_price=actual,
            avg_predicted_price=predicted,
            gap_percentage=gap_pct,
            overpriced_count=int(total * rng.uniform(0.20, 0.35)),
            underpriced_count=int(total * rng.uniform(0.15, 0.30)),
        ))
    return gaps


def get_market_overview(db: Optional[Session] = None) -> MarketOverview:
    stats = get_city_stats(db)
    prices = [s.avg_price for s in stats]
    sorted_stats = sorted(stats, key=lambda x: x.avg_price)

    total_listings = sum(s.listing_count for s in stats)
    avg_global = round(sum(prices) / len(prices), 2)

    # Most competitive = highest listing count
    most_competitive = max(stats, key=lambda x: x.listing_count).city

    return MarketOverview(
        total_listings=total_listings,
        cities_covered=len(stats),
        avg_global_price=avg_global,
        most_expensive_city=sorted_stats[-1].city,
        most_affordable_city=sorted_stats[0].city,
        most_competitive_city=most_competitive,
        city_stats=stats,
    )
