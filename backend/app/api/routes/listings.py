from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.auth.utils import get_current_user, require_roles
from app.core.database import get_db
from app.models.domain import NotificationSeverity, UserRole
from app.models.schemas import PropertyCreate, PropertyOut, PropertyUpdate
from app.services.notifications import create_notification
from app.services.properties import create_demo_properties, create_property, delete_property, get_property, list_properties, update_property

router = APIRouter(prefix="/properties", tags=["Properties"])


@router.post("", response_model=PropertyOut)
@router.post("/", response_model=PropertyOut, include_in_schema=False)
def create_property_route(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_roles(UserRole.user, UserRole.host, UserRole.admin)),
):
    property_record = create_property(db, current_user, payload)
    create_notification(
        db,
        user_id=current_user.id,
        title="Property onboarded",
        message=f"{property_record.title} is now ready for pricing and performance tracking.",
        severity=NotificationSeverity.info,
        category="property",
        payload={"property_id": property_record.id},
    )
    return property_record


@router.post("/demo", response_model=list[PropertyOut])
def create_demo_properties_route(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_roles(UserRole.user, UserRole.host, UserRole.admin)),
):
    property_records = create_demo_properties(db, current_user)
    if property_records:
        create_notification(
            db,
            user_id=current_user.id,
            title="Demo listings added",
            message=f"{len(property_records)} realistic listings were added to your host workspace.",
            severity=NotificationSeverity.info,
            category="property",
            payload={"count": len(property_records)},
        )
    return property_records


@router.get("", response_model=list[PropertyOut])
@router.get("/", response_model=list[PropertyOut], include_in_schema=False)
def list_properties_route(
    city: str | None = None,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    return list_properties(db, current_user, city)


@router.get("/{property_id}", response_model=PropertyOut)
def get_property_route(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    return get_property(db, property_id, current_user)


@router.patch("/{property_id}", response_model=PropertyOut)
def update_property_route(
    property_id: int,
    payload: PropertyUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    property_record = get_property(db, property_id, current_user)
    return update_property(db, property_record, payload)


@router.delete("/{property_id}")
def delete_property_route(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    property_record = get_property(db, property_id, current_user)
    delete_property(db, property_record)
    return {"status": "deleted"}
