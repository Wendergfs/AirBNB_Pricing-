"""
/api/v1/admin  — Admin panel endpoints (role=admin required)
"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db, ListingDB, PredictionLog
from app.auth.models import UserDB, UserOut, AdminUserUpdate, UserRole
from app.auth.utils import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


# ── Users ─────────────────────────────────────────────────────────────────────
@router.get("/users", response_model=List[UserOut])
def list_users(
    skip: int = 0,
    limit: int = 100,
    role: Optional[UserRole] = None,
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    """List all registered users."""
    q = db.query(UserDB)
    if role:
        q = q.filter(UserDB.role == role)
    return q.offset(skip).limit(limit).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: UserDB = Depends(require_admin),
):
    """Update user role or active status."""
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own admin account")

    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.full_name is not None:
        user.full_name = payload.full_name
    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: UserDB = Depends(require_admin),
):
    """Delete a user account."""
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    db.delete(user)
    db.commit()


# ── Dashboard stats ───────────────────────────────────────────────────────────
@router.get("/stats")
def admin_stats(
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    """Platform-wide statistics for admin dashboard."""
    total_users     = db.query(UserDB).count()
    active_users    = db.query(UserDB).filter(UserDB.is_active == True).count()
    admin_users     = db.query(UserDB).filter(UserDB.role == UserRole.admin).count()
    total_listings  = db.query(ListingDB).count()
    total_preds     = db.query(PredictionLog).count()

    # Recent signups (last 7 days)
    from datetime import timedelta
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_signups = db.query(UserDB).filter(UserDB.created_at >= week_ago).count()

    # Prediction logs
    recent_preds = db.query(PredictionLog).filter(
        PredictionLog.created_at >= week_ago
    ).count()

    # Top predicted cities
    from sqlalchemy import func
    top_cities = (
        db.query(PredictionLog.city, func.count(PredictionLog.id).label("count"))
        .group_by(PredictionLog.city)
        .order_by(func.count(PredictionLog.id).desc())
        .limit(5)
        .all()
    )

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "admins": admin_users,
            "recent_signups_7d": recent_signups,
        },
        "listings": {
            "total": total_listings,
        },
        "predictions": {
            "total": total_preds,
            "recent_7d": recent_preds,
            "top_cities": [{"city": c, "count": n} for c, n in top_cities],
        },
    }


# ── Prediction logs ───────────────────────────────────────────────────────────
@router.get("/prediction-logs")
def prediction_logs(
    skip: int = 0,
    limit: int = 50,
    city: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_admin),
):
    """View all prediction requests."""
    q = db.query(PredictionLog)
    if city:
        q = q.filter(PredictionLog.city == city)
    logs = q.order_by(PredictionLog.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": l.id,
            "city": l.city,
            "room_type": l.room_type,
            "bedrooms": l.bedrooms,
            "review_score": l.review_score,
            "predicted_price": l.predicted_price,
            "created_at": l.created_at,
        }
        for l in logs
    ]
