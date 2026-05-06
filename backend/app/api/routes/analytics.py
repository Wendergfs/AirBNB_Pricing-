from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.auth.utils import get_current_user_optional, require_roles
from app.core.database import get_db
from app.models.domain import UserRole
from app.models.schemas import AdminOverviewResponse, DashboardResponse, PredictionHistoryItem
from app.services import analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    city: str | None = None,
    country: str | None = None,
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_current_user_optional),
):
    return analytics.dashboard(db, current_user, city, country)


@router.get("/market-map")
def market_map(city: str | None = None, country: str | None = None):
    return analytics.market_map(city, country)


@router.get("/zone-comparison")
def zone_comparison(city: str, country: str | None = None):
    return analytics.zone_comparison(city, country)


@router.get("/history", response_model=list[PredictionHistoryItem])
def prediction_history(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_roles(UserRole.user, UserRole.host, UserRole.investor, UserRole.admin)),
):
    return analytics.prediction_history(db, current_user)


@router.get("/admin-overview", response_model=AdminOverviewResponse)
def admin_overview(
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_roles(UserRole.admin)),
):
    return analytics.admin_overview(db)
