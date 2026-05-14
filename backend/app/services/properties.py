from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.models.domain import PropertyDB, UserRole
from app.models.schemas import PropertyCreate, PropertyUpdate


DEMO_LISTINGS = [
    {
        "title": "Lac 2 business apartment",
        "description": "Bright apartment near offices, restaurants, and the lake promenade. Strong weekday demand and easy airport access.",
        "image_url": "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1200&q=80",
        "city": "Tunis",
        "country": "Tunisia",
        "zone": "Lac 2",
        "property_type": "Apartment",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 1.5,
        "beds": 2,
        "guests": 4,
        "minimum_nights": 2,
        "base_occupancy_rate": 0.74,
        "review_score": 4.8,
        "review_count": 64,
        "availability_365": 210,
        "amenities": ["Wifi", "Air conditioning", "Dedicated workspace", "Parking"],
        "is_superhost": True,
        "instant_book": True,
    },
    {
        "title": "La Marsa coastal studio",
        "description": "Compact seaside studio for couples and remote workers. Best positioned for weekend and summer demand.",
        "image_url": "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=1200&q=80",
        "city": "Tunis",
        "country": "Tunisia",
        "zone": "La Marsa",
        "property_type": "Studio",
        "room_type": "Entire home/apt",
        "bedrooms": 1,
        "bathrooms": 1,
        "beds": 1,
        "guests": 2,
        "minimum_nights": 2,
        "base_occupancy_rate": 0.78,
        "review_score": 4.7,
        "review_count": 48,
        "availability_365": 235,
        "amenities": ["Wifi", "Beach access", "Air conditioning"],
        "is_superhost": False,
        "instant_book": True,
    },
    {
        "title": "Paris premium one-bedroom",
        "description": "Central one-bedroom close to transit and cultural demand. Strong ADR, higher regulation and saturation watch.",
        "image_url": "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1200&q=80",
        "city": "Paris",
        "country": "France",
        "zone": "Le Marais",
        "property_type": "Apartment",
        "room_type": "Entire home/apt",
        "bedrooms": 1,
        "bathrooms": 1,
        "beds": 1,
        "guests": 2,
        "minimum_nights": 3,
        "base_occupancy_rate": 0.72,
        "review_score": 4.9,
        "review_count": 92,
        "availability_365": 180,
        "amenities": ["Wifi", "Kitchen", "Washer", "Dedicated workspace"],
        "is_superhost": True,
        "instant_book": False,
    },
    {
        "title": "Barcelona design loft",
        "description": "Design-led loft with strong leisure appeal. Excellent demand but requires tighter risk monitoring.",
        "image_url": "https://images.unsplash.com/photo-1484154218962-a197022b5858?auto=format&fit=crop&w=1200&q=80",
        "city": "Barcelona",
        "country": "Spain",
        "zone": "Eixample",
        "property_type": "Loft",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 2,
        "beds": 2,
        "guests": 4,
        "minimum_nights": 3,
        "base_occupancy_rate": 0.77,
        "review_score": 4.8,
        "review_count": 76,
        "availability_365": 205,
        "amenities": ["Wifi", "Air conditioning", "Kitchen", "Balcony"],
        "is_superhost": True,
        "instant_book": True,
    },
]


def create_property(db: Session, owner: UserDB, payload: PropertyCreate) -> PropertyDB:
    if owner.role not in {UserRole.user, UserRole.host, UserRole.admin}:
        raise HTTPException(status_code=403, detail="Only hosts and admins can create properties")
    property_record = PropertyDB(owner_id=owner.id, **payload.model_dump())
    db.add(property_record)
    db.commit()
    db.refresh(property_record)
    return property_record


def create_demo_properties(db: Session, owner: UserDB) -> list[PropertyDB]:
    if owner.role not in {UserRole.user, UserRole.host, UserRole.admin}:
        raise HTTPException(status_code=403, detail="Only hosts and admins can create properties")

    created: list[PropertyDB] = []
    existing_titles = {
        row[0]
        for row in db.query(PropertyDB.title).filter(PropertyDB.owner_id == owner.id).all()
    }
    for payload in DEMO_LISTINGS:
        if payload["title"] in existing_titles:
            continue
        record = PropertyDB(owner_id=owner.id, **payload)
        db.add(record)
        created.append(record)
    db.commit()
    for record in created:
        db.refresh(record)
    return created


def list_properties(db: Session, current_user: UserDB, city: str | None = None) -> list[PropertyDB]:
    query = db.query(PropertyDB)
    if current_user.role in {UserRole.user, UserRole.host}:
        query = query.filter(PropertyDB.owner_id == current_user.id)
    if city:
        query = query.filter(PropertyDB.city == city)
    return query.order_by(PropertyDB.created_at.desc()).all()


def get_property(db: Session, property_id: int, current_user: UserDB) -> PropertyDB:
    property_record = db.query(PropertyDB).filter(PropertyDB.id == property_id).first()
    if property_record is None:
        raise HTTPException(status_code=404, detail="Property not found")
    if current_user.role in {UserRole.user, UserRole.host} and property_record.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not have access to this property")
    return property_record


def update_property(db: Session, property_record: PropertyDB, payload: PropertyUpdate) -> PropertyDB:
    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(property_record, field, value)
    db.commit()
    db.refresh(property_record)
    return property_record


def delete_property(db: Session, property_record: PropertyDB) -> None:
    db.delete(property_record)
    db.commit()
