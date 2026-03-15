"""
/api/v1/auth  — Register, Login, Logout, Profile
"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.auth.models import UserDB, UserRegister, UserLogin, UserOut, TokenResponse, UserRole
from app.auth.utils import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Secret code to register as admin
ADMIN_SECRET = "ADMIN2024"


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    """Register a new user. Use admin_code='ADMIN2024' to register as admin."""
    if db.query(UserDB).filter(UserDB.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(UserDB).filter(UserDB.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    role = UserRole.admin if payload.admin_code == ADMIN_SECRET else UserRole.user

    user = UserDB(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """Login with email + password."""
    user = db.query(UserDB).filter(UserDB.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    user.last_login = datetime.utcnow()
    db.commit()

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: UserDB = Depends(get_current_user)):
    """Get current logged-in user profile."""
    return current_user


@router.post("/logout")
def logout():
    """Logout — client should discard the token."""
    return {"message": "Logged out successfully"}
