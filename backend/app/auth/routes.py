from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.models import (
    AdminUserUpdate,
    NotificationOut,
    TokenResponse,
    UserDB,
    UserLogin,
    UserOut,
    UserProfileUpdate,
    UserRegister,
)
from app.auth.utils import create_access_token, get_current_user, hash_password, verify_password
from app.core.config import settings
from app.core.database import get_db
from app.models.domain import UserRole
from app.services.notifications import list_notifications, mark_all_notifications_read, mark_notification_read

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _role_value(role: UserRole | str) -> str:
    return role.value if isinstance(role, UserRole) else str(role)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(UserDB).filter(UserDB.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(UserDB).filter(UserDB.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    role = payload.role_preference
    if role == UserRole.user:
        role = UserRole.host
    if payload.admin_invite_code:
        if payload.admin_invite_code != settings.ADMIN_INVITE_CODE:
            raise HTTPException(status_code=400, detail="Invalid admin invite code")
        role = UserRole.admin
    elif role == UserRole.admin:
        role = UserRole.host

    user = UserDB(
        email=payload.email.lower(),
        username=payload.username,
        full_name=payload.full_name,
        company=payload.company or None,
        hashed_password=hash_password(payload.password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": _role_value(user.role)})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == payload.email.lower()).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": _role_value(user.role)})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: UserDB = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/notifications", response_model=list[NotificationOut])
def get_notifications(
    limit: int = 12,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    return list_notifications(db, current_user, limit=limit)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def read_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    notification = mark_notification_read(db, current_user, notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return notification


@router.post("/notifications/read-all")
def read_all_notifications(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user),
):
    count = mark_all_notifications_read(db, current_user)
    return {"updated": count}


@router.get("/roles")
def list_roles():
    return [
        {"label": role.value.title(), "value": role.value}
        for role in UserRole
        if role != UserRole.user
    ]


@router.post("/logout")
def logout():
    return {"message": "Logged out successfully"}
