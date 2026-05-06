from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.utils import get_current_user_optional
from app.core.database import get_db
from app.ml.predictor import predictor
from app.models.domain import PredictionLog, UserDB
from app.models.schemas import (
    PricingRequest,
    PricingResponse,
    ReferenceOption,
    ReferenceDataResponse,
    SimulationRequest,
    SimulationResponse,
)
from app.services.notifications import create_notification
from app.models.domain import NotificationSeverity

router = APIRouter(tags=["Pricing Engine"])


def _persist_prediction(db: Session, user: UserDB | None, payload: PricingRequest, result: dict) -> int:
    record = PredictionLog(
        user_id=user.id if user else None,
        property_id=payload.property_id,
        city=payload.city,
        zone=payload.zone or payload.neighbourhood,
        property_type=payload.property_type,
        room_type=payload.room_type,
        currency=result["currency"],
        predicted_price=result["predicted_price_local"],
        confidence_low=result["confidence_interval"]["low"],
        confidence_high=result["confidence_interval"]["high"],
        occupancy_rate=result["occupancy_rate"],
        revenue_estimate=result["revenue_estimate"]["projected_monthly_revenue"],
        competitiveness_score=result["competitiveness_score"],
        request_payload=payload.model_dump(),
        response_payload=result,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    if user:
        severity = NotificationSeverity.warning if result["market_position"] == "above_market" else NotificationSeverity.info
        create_notification(
            db,
            user_id=user.id,
            title="New pricing recommendation ready",
            message=(
                f"{payload.city}: {result['predicted_price_local']} {result['currency']} "
                f"with {round(result['revenue_estimate']['occupancy_rate'] * 100, 1)}% expected occupancy."
            ),
            severity=severity,
            category="pricing",
            payload={"prediction_id": record.id},
        )
    return record.id


@router.post("/pricing/predict", response_model=PricingResponse)
@router.post("/predict/", response_model=PricingResponse, include_in_schema=False)
def predict_price(
    payload: PricingRequest,
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_current_user_optional),
):
    result = predictor.predict(payload.model_dump())
    prediction_id = _persist_prediction(db, current_user, payload, result)
    result["prediction_id"] = prediction_id
    return PricingResponse(**result)


@router.post("/pricing/simulate", response_model=SimulationResponse)
def simulate_pricing(payload: SimulationRequest):
    result = predictor.simulate(payload.baseline.model_dump(), [item.model_dump() for item in payload.scenarios])
    return SimulationResponse(**result)


@router.get("/pricing/reference-data", response_model=ReferenceDataResponse)
def reference_data():
    return predictor.reference_data()


@router.get("/cities", response_model=list[ReferenceOption])
def list_cities(country: str | None = Query(default=None)):
    return [
        {"label": market["city"], "value": market["city"]}
        for market in predictor.reference_data()["markets"]
        if country is None or market["country"].lower() == country.lower()
    ]


@router.get("/zones", response_model=list[ReferenceOption])
def list_zones(city: str | None = Query(default=None), country: str | None = Query(default=None)):
    reference = predictor.reference_data()["markets"]
    if city:
        market_profile = predictor.get_market(city, country)
        if not any(market["city"].lower() == city.lower() for market in reference):
            return [{"label": zone.name, "value": zone.name} for zone in market_profile.zones]
        for market in reference:
            if market["city"].lower() == city.lower():
                return market["zones"]
        return []
    zones: dict[str, dict] = {}
    for market in reference:
        for zone in market["zones"]:
            zones[zone["value"]] = zone
    return list(zones.values())


@router.get("/property-types", response_model=list[ReferenceOption])
def list_property_types():
    return predictor.reference_data()["property_types"]


@router.get("/predict/cities", include_in_schema=False)
def legacy_cities():
    return predictor.reference_data()["markets"]


@router.get("/predict/room-types", include_in_schema=False)
def room_types():
    return predictor.reference_data()["room_types"]
