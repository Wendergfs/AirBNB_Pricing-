"""
/api/v1/predict  — Price prediction endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db, PredictionLog
from app.models.schemas import PredictionRequest, PredictionResponse
from app.ml.predictor import predictor

router = APIRouter(prefix="/predict", tags=["Prediction"])


@router.post("/", response_model=PredictionResponse)
def predict_price(payload: PredictionRequest, db: Session = Depends(get_db)):
    """
    Predict the optimal nightly price for an Airbnb listing.

    - Accepts city, room_type, bedrooms, bathrooms, review_score, etc.
    - Returns price in USD + local currency with confidence interval.
    """
    try:
        result = predictor.predict(payload.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction error: {exc}")

    # Log prediction to DB
    log = PredictionLog(
        city=payload.city,
        room_type=payload.room_type,
        bedrooms=payload.bedrooms,
        review_score=payload.review_score,
        predicted_price=result["predicted_price_usd"],
    )
    db.add(log)
    db.commit()

    return PredictionResponse(**result)


@router.get("/cities")
def list_cities():
    """Return available cities and their currencies."""
    from app.ml.predictor import CITY_CURRENCY, CITY_BASE_PRICES
    return [
        {
            "city": city,
            "currency": CITY_CURRENCY[city][0],
            "avg_market_price": CITY_BASE_PRICES[city],
        }
        for city in CITY_BASE_PRICES
    ]


@router.get("/room-types")
def list_room_types():
    """Return available room types."""
    return [
        {"value": "Entire home/apt",  "label": "Entire Home / Apt"},
        {"value": "Private room",     "label": "Private Room"},
        {"value": "Shared room",      "label": "Shared Room"},
        {"value": "Hotel room",       "label": "Hotel Room"},
    ]
