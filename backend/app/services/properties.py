from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.models.domain import PropertyDB, UserRole
from app.models.schemas import PropertyCreate, PropertyUpdate


def create_property(db: Session, owner: UserDB, payload: PropertyCreate) -> PropertyDB:
    if owner.role not in {UserRole.user, UserRole.host, UserRole.admin}:
        raise HTTPException(status_code=403, detail="Only hosts and admins can create properties")
    property_record = PropertyDB(owner_id=owner.id, **payload.model_dump())
    db.add(property_record)
    db.commit()
    db.refresh(property_record)
    return property_record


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
