from __future__ import annotations

import hashlib
import hmac
import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.core.config import settings
from app.core.database import get_db
from app.models.domain import UserRole

logger = logging.getLogger(__name__)

oauth2_optional_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login",
    auto_error=False,
)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    iterations = 480000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"{iterations}${salt.hex()}${digest.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        iterations_str, salt_hex, digest_hex = hashed_password.split("$", 2)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode(),
            bytes.fromhex(salt_hex),
            int(iterations_str),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except ValueError:
        return False


def create_access_token(data: dict) -> str:
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(minutes=settings.TOKEN_EXPIRE_MINUTES)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        logger.warning("JWT decode failed for token prefix=%s", token[:12] if token else "missing")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc


def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_optional_scheme),
    db: Session = Depends(get_db),
) -> UserDB:
    if not token:
        logger.warning(
            "Missing bearer token for %s %s auth_header=%s",
            request.method,
            request.url.path,
            request.headers.get("authorization"),
        )
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        logger.warning("Token payload missing subject for %s %s", request.method, request.url.path)
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = db.query(UserDB).filter(UserDB.id == int(user_id)).first()
    if user is None:
        logger.warning("Token subject %s not found for %s %s", user_id, request.method, request.url.path)
        raise HTTPException(status_code=401, detail="User not found")
    if not user.is_active:
        logger.warning("Inactive user %s attempted %s %s", user.id, request.method, request.url.path)
        raise HTTPException(status_code=403, detail="Account disabled")
    return user


def get_current_user_optional(
    request: Request,
    token: Optional[str] = Depends(oauth2_optional_scheme),
    db: Session = Depends(get_db),
) -> UserDB | None:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        logger.warning("Optional auth token invalid for %s %s", request.method, request.url.path)
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    return db.query(UserDB).filter(UserDB.id == int(user_id)).first()


def require_roles(*roles: UserRole):
    def _require(current_user: UserDB = Depends(get_current_user)) -> UserDB:
        if current_user.role not in roles:
            allowed = ", ".join(role.value for role in roles)
            raise HTTPException(status_code=403, detail=f"Requires role: {allowed}")
        return current_user

    return _require


def require_admin(current_user: UserDB = Depends(get_current_user)) -> UserDB:
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
