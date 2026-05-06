from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.models import AdminUserUpdate, UserDB, UserOut
from app.auth.utils import require_admin
from app.core.database import get_db
from app.core.metrics import metrics_store
from app.models.domain import PredictionLog, PropertyDB
from app.services import analytics

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    payload = analytics.admin_overview(db)
    payload["metrics"] = metrics_store.snapshot()
    return payload


@router.get("/users", response_model=list[UserOut])
def users(
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    return db.query(UserDB).order_by(UserDB.created_at.desc()).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: UserDB = Depends(require_admin),
):
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own account")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.get("/system")
def system_state(
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    return {
        "properties": db.query(PropertyDB).count(),
        "predictions": db.query(PredictionLog).count(),
        "metrics": metrics_store.snapshot(),
    }
