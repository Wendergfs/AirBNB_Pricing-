from __future__ import annotations

import random
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.ml.predictor import MARKET_PROFILES, predictor
from app.models.domain import NotificationDB, PredictionLog, PropertyDB, UserRole


def _seed(value: str) -> int:
    return sum(ord(char) for char in value)


def _safe_text(value: str | None, fallback: str) -> str:
    if value is None:
        return fallback
    value = str(value).strip()
    return value or fallback


def _safe_number(value: float | int | None, fallback: float = 0.0) -> float:
    if value is None:
        return fallback
    return float(value)


def _price_distribution(avg_price: float) -> list[dict]:
    buckets = []
    for index, factor in enumerate([0.55, 0.75, 0.95, 1.1, 1.3, 1.55]):
        buckets.append(
            {
                "bucket": f"{int(avg_price * factor * 0.8)}-{int(avg_price * factor)}",
                "count": max(8, int(64 - abs(3 - index) * 10)),
            }
        )
    return buckets


def _trend_series(avg_price: float, occupancy: float) -> list[dict]:
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    current_month = datetime.now(timezone.utc).month - 1
    series = []
    for offset in range(12):
        month_index = (current_month - 11 + offset) % 12
        factor = 0.91 + (month_index % 6) * 0.04
        price = round(avg_price * factor, 2)
        occ = round(min(max(occupancy + (factor - 1) * 0.16, 0.35), 0.9), 2)
        series.append(
            {
                "period": month_names[month_index],
                "price": price,
                "occupancy": occ,
                "revenue": round(price * occ * 30, 2),
            }
        )
    return series


def market_map(city: str | None = None, country: str | None = None) -> list[dict]:
    selected_markets = [predictor.get_market(city, country)] if city else list(MARKET_PROFILES.values())
    points = []
    for market in selected_markets:
        for zone in market.zones:
            rng = random.Random(_seed(f"{market.city}-{zone.name}"))
            avg_price_usd = round(market.avg_price_usd * zone.multiplier * rng.uniform(0.95, 1.07), 2)
            avg_price = round(avg_price_usd / market.usd_per_local_unit, 2)
            occupancy = round(min(max(market.default_occupancy_rate + rng.uniform(-0.06, 0.06), 0.35), 0.9), 2)
            predicted_price = round(avg_price * rng.uniform(0.94, 1.08), 2)
            points.append(
                {
                    "id": f"{market.city}-{zone.name}".lower().replace(" ", "-"),
                    "title": f"{zone.name} benchmark",
                    "city": market.city,
                    "zone": zone.name,
                    "currency": market.currency,
                    "latitude": round(zone.lat + rng.uniform(-0.01, 0.01), 5),
                    "longitude": round(zone.lon + rng.uniform(-0.01, 0.01), 5),
                    "avg_price": avg_price,
                    "predicted_price": predicted_price,
                    "occupancy_rate": occupancy,
                    "revenue_potential": round(avg_price * occupancy * 30, 2),
                    "competitiveness_score": round(rng.uniform(66, 94), 1),
                }
            )
    return points


def zone_comparison(city: str, country: str | None = None) -> list[dict]:
    market = predictor.get_market(city, country)
    insights = []
    for zone in market.zones:
        rng = random.Random(_seed(f"zone-{city}-{zone.name}"))
        avg_price_usd = round(market.avg_price_usd * zone.multiplier * rng.uniform(0.96, 1.08), 2)
        avg_price = round(avg_price_usd / market.usd_per_local_unit, 2)
        occupancy = round(min(max(market.default_occupancy_rate + rng.uniform(-0.05, 0.07), 0.35), 0.9), 2)
        supply = round(rng.uniform(0.4, 1.0), 2)
        demand = round(min(max(market.demand_index + rng.uniform(-0.08, 0.12), 0.72), 1.35), 2)
        insights.append(
            {
                "zone": zone.name,
                "city": city,
                "avg_price": avg_price,
                "occupancy_rate": occupancy,
                "roi_score": round(avg_price * occupancy / max(supply, 0.3), 2),
                "demand_index": demand,
                "supply_index": supply,
            }
        )
    return sorted(insights, key=lambda item: item["roi_score"], reverse=True)


def _host_property_performance(db: Session, user: UserDB) -> list[dict]:
    properties = db.query(PropertyDB).filter(PropertyDB.owner_id == user.id).all()
    results = []
    for property_record in properties:
        request_payload = {
            "city": property_record.city,
            "country": property_record.country,
            "zone": property_record.zone,
            "property_type": property_record.property_type,
            "room_type": property_record.room_type,
            "bedrooms": property_record.bedrooms,
            "bathrooms": property_record.bathrooms,
            "beds": property_record.beds,
            "guests": property_record.guests,
            "minimum_nights": property_record.minimum_nights,
            "review_score": property_record.review_score,
            "review_count": property_record.review_count,
            "availability_365": property_record.availability_365,
            "base_occupancy_rate": property_record.base_occupancy_rate,
            "amenities": property_record.amenities,
            "latitude": property_record.latitude,
            "longitude": property_record.longitude,
            "superhost": property_record.is_superhost,
            "instant_book": property_record.instant_book,
            "season": "shoulder",
        }
        pricing = predictor.predict(request_payload)
        results.append(
            {
                "property_id": property_record.id,
                "title": property_record.title,
                "city": property_record.city,
                "zone": property_record.zone,
                "recommended_price": pricing["predicted_price_local"],
                "occupancy_rate": pricing["occupancy_rate"],
                "monthly_revenue": pricing["revenue_estimate"]["projected_monthly_revenue"],
                "market_position": pricing["market_position"],
            }
        )
    return results


def dashboard(db: Session, user: UserDB | None, city: str | None = None, country: str | None = None) -> dict:
    market = predictor.get_market(city or "New York", country)
    role = user.role if user else "guest"
    notifications = []
    if user:
        notifications = (
            db.query(NotificationDB)
            .filter(NotificationDB.user_id == user.id)
            .order_by(NotificationDB.created_at.desc())
            .limit(6)
            .all()
        )

    kpis = [
        {
            "label": "Avg nightly rate",
            "value": round(market.avg_price_usd if market.currency == "USD" else market.avg_price_usd / market.usd_per_local_unit, 2),
            "delta": 6.4,
            "trend": "up",
            "helper": f"{market.city} benchmark in {market.currency}",
            "format": "currency",
        },
        {
            "label": "Typical occupancy",
            "value": round(market.default_occupancy_rate * 100, 1),
            "delta": 2.7,
            "trend": "up",
            "helper": "30-day expected occupancy",
            "format": "percent",
        },
        {
            "label": "Revenue potential",
            "value": round(market.avg_price_usd * market.default_occupancy_rate * 30, 2),
            "delta": 7.9,
            "trend": "up",
            "helper": "Baseline monthly revenue",
            "format": "currency",
        },
        {
            "label": "Demand index",
            "value": round(market.demand_index * 100, 1),
            "delta": 1.8,
            "trend": "up",
            "helper": "Weighted market demand signal",
            "format": "score",
        },
    ]

    top_recommendations = predictor.predict(
        {
            "city": market.city,
            "country": market.country,
            "zone": market.zones[0].name,
            "property_type": "Apartment",
            "room_type": "Entire home/apt",
            "bedrooms": 2,
            "bathrooms": 1,
            "beds": 2,
            "guests": 4,
            "minimum_nights": 2,
            "review_score": 4.6,
            "review_count": 48,
            "availability_365": 230,
            "base_occupancy_rate": market.default_occupancy_rate,
            "amenities": ["Wifi", "Dedicated workspace"],
            "season": "shoulder",
            "superhost": True,
            "instant_book": True,
        }
    )["recommendations"]

    property_performance = (
        _host_property_performance(db, user) if user and user.role in {UserRole.user, UserRole.host} else []
    )
    investment_opportunities = zone_comparison(market.city, market.country)[:3] if user and user.role in {UserRole.investor, UserRole.admin} else []

    return {
        "role": role,
        "headline": f"{market.city} intelligence workspace",
        "kpis": kpis,
        "price_distribution": _price_distribution(market.avg_price_usd),
        "trend_series": _trend_series(market.avg_price_usd, market.default_occupancy_rate),
        "market_map": market_map(city=market.city, country=market.country),
        "zone_comparison": zone_comparison(market.city, market.country),
        "notifications": notifications,
        "top_recommendations": top_recommendations,
        "property_performance": property_performance,
        "investment_opportunities": investment_opportunities,
    }


def prediction_history(db: Session, user: UserDB) -> list[dict]:
    query = db.query(PredictionLog).order_by(PredictionLog.created_at.desc())
    if user.role in {UserRole.user, UserRole.host}:
        query = query.filter(PredictionLog.user_id == user.id)
    predictions = query.limit(12).all()
    return [
        {
            "id": item.id,
            "city": _safe_text(item.city, "Unknown market"),
            "zone": item.zone,
            "property_type": _safe_text(item.property_type, "Unknown"),
            "room_type": _safe_text(item.room_type, "Unknown"),
            "predicted_price": _safe_number(item.predicted_price),
            "occupancy_rate": _safe_number(item.occupancy_rate),
            "revenue_estimate": _safe_number(item.revenue_estimate),
            "competitiveness_score": _safe_number(item.competitiveness_score),
            "created_at": item.created_at,
        }
        for item in predictions
    ]


def admin_overview(db: Session) -> dict:
    users = db.query(UserDB).all()
    recent_predictions = db.query(PredictionLog).order_by(PredictionLog.created_at.desc()).limit(10).all()
    properties_count = db.query(PropertyDB).count()
    predictions_count = db.query(PredictionLog).count()

    kpis = [
        {
            "label": "Users",
            "value": len(users),
            "delta": 12.0,
            "trend": "up",
            "helper": "Registered platform accounts",
            "format": "count",
        },
        {
            "label": "Properties",
            "value": properties_count,
            "delta": 8.0,
            "trend": "up",
            "helper": "Managed host inventory",
            "format": "count",
        },
        {
            "label": "Predictions",
            "value": predictions_count,
            "delta": 18.0,
            "trend": "up",
            "helper": "Pricing engine usage",
            "format": "count",
        },
        {
            "label": "Active hosts",
            "value": sum(1 for user in users if user.role in {UserRole.user, UserRole.host} and user.is_active),
            "delta": 4.0,
            "trend": "up",
            "helper": "Currently active host accounts",
            "format": "count",
        },
    ]

    users_payload = []
    for user in users:
        users_payload.append(
            {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name or user.username,
                "role": user.role,
                "is_active": user.is_active,
                "created_at": user.created_at,
                "properties_count": len(user.properties),
                "predictions_count": len(user.predictions),
            }
        )

    recent_predictions_payload = [
        {
            "id": item.id,
            "city": _safe_text(item.city, "Unknown market"),
            "zone": item.zone,
            "property_type": _safe_text(item.property_type, "Unknown"),
            "room_type": _safe_text(item.room_type, "Unknown"),
            "predicted_price": _safe_number(item.predicted_price),
            "occupancy_rate": _safe_number(item.occupancy_rate),
            "revenue_estimate": _safe_number(item.revenue_estimate),
            "competitiveness_score": _safe_number(item.competitiveness_score),
            "created_at": item.created_at,
        }
        for item in recent_predictions
    ]

    last_prediction = db.query(func.max(PredictionLog.created_at)).scalar()
    system_metrics = [
        {
            "name": "Database",
            "value": "Connected",
            "status": "healthy",
        },
        {
            "name": "Model version",
            "value": predictor.predict(
                {
                    "city": "New York",
                    "country": "United States",
                    "zone": "Manhattan",
                    "property_type": "Apartment",
                    "room_type": "Entire home/apt",
                    "bedrooms": 1,
                    "bathrooms": 1,
                    "beds": 1,
                    "guests": 2,
                    "minimum_nights": 2,
                    "review_score": 4.7,
                    "review_count": 40,
                    "availability_365": 180,
                    "base_occupancy_rate": 0.73,
                    "amenities": ["Wifi"],
                    "season": "shoulder",
                    "superhost": False,
                    "instant_book": False,
                }
            )["model_version"],
            "status": "healthy",
        },
        {
            "name": "Last prediction",
            "value": last_prediction.isoformat() if last_prediction else "No predictions yet",
            "status": "healthy" if last_prediction else "idle",
        },
    ]

    return {
        "kpis": kpis,
        "users": users_payload,
        "recent_predictions": recent_predictions_payload,
        "system_metrics": system_metrics,
    }
