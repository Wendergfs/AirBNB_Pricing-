from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.ml.predictor import predictor
from app.models.domain import PredictionLog, PropertyDB, UserDB as UserRow


def effective_chat_role(user: UserDB | None) -> str:
    if user is None:
        return "guest"
    r = user.role.value if hasattr(user.role, "value") else str(user.role)
    if r == "user":
        return "host"
    if r in {"host", "investor", "admin"}:
        return r
    return "guest"


def latest_prediction_for_user(db: Session, user: UserDB | None, prediction_id: int | None) -> PredictionLog | None:
    query = db.query(PredictionLog)
    if prediction_id:
        return query.filter(PredictionLog.id == prediction_id).first()
    if user is None:
        return query.order_by(PredictionLog.created_at.desc()).first()
    return query.filter(PredictionLog.user_id == user.id).order_by(PredictionLog.created_at.desc()).first()


def property_context(db: Session, user: UserDB | None, property_id: int | None) -> PropertyDB | None:
    if property_id is None:
        if user is None:
            return None
        return db.query(PropertyDB).filter(PropertyDB.owner_id == user.id).order_by(PropertyDB.created_at.desc()).first()
    return db.query(PropertyDB).filter(PropertyDB.id == property_id).first()


def workspace_snapshot(db: Session, user: UserDB | None) -> dict:
    if user is None:
        return {
            "signed_in": False,
            "role": None,
            "chat_role": "guest",
            "property_count": 0,
            "cities": [],
            "predictions_count": 0,
            "last_city": None,
            "platform_totals": None,
        }
    prop_count = db.query(func.count(PropertyDB.id)).filter(PropertyDB.owner_id == user.id).scalar() or 0
    cities_rows = (
        db.query(PropertyDB.city).filter(PropertyDB.owner_id == user.id).distinct().order_by(PropertyDB.city.asc()).limit(8).all()
    )
    cities = [row[0] for row in cities_rows if row[0]]
    pred_count = db.query(func.count(PredictionLog.id)).filter(PredictionLog.user_id == user.id).scalar() or 0
    last_pred = (
        db.query(PredictionLog.city).filter(PredictionLog.user_id == user.id).order_by(PredictionLog.created_at.desc()).first()
    )
    chat_role = effective_chat_role(user)
    out = {
        "signed_in": True,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "chat_role": chat_role,
        "property_count": int(prop_count),
        "cities": cities,
        "predictions_count": int(pred_count),
        "last_city": last_pred[0] if last_pred else None,
        "platform_totals": None,
    }
    r = user.role.value if hasattr(user.role, "value") else str(user.role)
    if r == "admin":
        try:
            out["platform_totals"] = {
                "users": int(db.query(func.count(UserRow.id)).scalar() or 0),
                "properties": int(db.query(func.count(PropertyDB.id)).scalar() or 0),
                "predictions": int(db.query(func.count(PredictionLog.id)).scalar() or 0),
            }
        except Exception:
            out["platform_totals"] = {}
    return out


def markets_summary() -> str:
    ref = predictor.reference_data()
    markets = ref.get("markets", [])
    parts = [f"{m['city']} ({m['country']}, {m['currency']})" for m in markets[:14]]
    return ", ".join(parts)


def tunisia_blurb() -> str:
    m = predictor.get_market("Tunis")
    zones = ", ".join(z.name for z in m.zones)
    return (
        f"Tunisia profile **{m.city}** ({m.currency}): typical occupancy ~{round(m.default_occupancy_rate * 100)}%, "
        f"reference zones: {zones}. Model listings with city Tunis in Host studio."
    )


def resolve_payload(
    db: Session,
    user: UserDB | None,
    prediction_id: int | None,
    property_id: int | None,
) -> tuple[dict, list[dict], str]:
    latest_prediction = latest_prediction_for_user(db, user, prediction_id)
    property_record = property_context(db, user, property_id)
    sources: list[dict] = []

    if latest_prediction:
        payload = latest_prediction.response_payload
        sources.append({"type": "prediction", "id": latest_prediction.id, "city": latest_prediction.city})
        return payload, sources, "latest_prediction"

    if property_record:
        payload = predictor.predict(
            {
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
        )
        sources.append({"type": "property", "id": property_record.id, "city": property_record.city})
        return payload, sources, "primary_property"

    payload = predictor.predict(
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
            "review_count": 50,
            "availability_365": 200,
            "base_occupancy_rate": 0.73,
            "amenities": ["Wifi", "Dedicated workspace"],
            "season": "shoulder",
            "superhost": True,
            "instant_book": True,
        }
    )
    sources.append({"type": "market", "city": "New York", "note": "demo_baseline"})
    return payload, sources, "demo_market"


def workspace_sentence(ws: dict) -> str:
    if not ws["signed_in"]:
        return "Session **guest** — sign in so answers anchor on **your** predictions and listings."
    pc = ws["property_count"]
    prop_line = f"**{pc}** propert{'ies' if pc != 1 else 'y'}" if pc else "no saved properties yet"
    bits = [
        f"**{ws.get('chat_role', 'host')}** workspace",
        prop_line,
        f"**{ws['predictions_count']}** prediction(s)",
    ]
    if ws["cities"]:
        bits.append(f"cities: {', '.join(ws['cities'])}")
    if ws["last_city"]:
        bits.append(f"last prediction city **{ws['last_city']}**")
    if ws.get("platform_totals"):
        t = ws["platform_totals"]
        bits.append(f"platform totals (admin): **{t.get('users')}** users, **{t.get('properties')}** properties, **{t.get('predictions')}** predictions")
    return " · ".join(bits) + "."
