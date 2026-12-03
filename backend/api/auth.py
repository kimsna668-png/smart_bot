from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.core.rate_limit import hit
from backend.core.security import (
    create_access_token, get_current_admin, hash_password, verify_password,
)
from backend.core.config import settings
from backend.db import get_db
from backend.models import Admin
from backend.schemas.api import AdminOut, LoginRequest, Token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


async def _authenticate(db: AsyncSession, email: str, password: str, request: Request) -> Admin:
    ip = request.client.host if request.client else "unknown"
    if not await hit(f"login:{ip}:{email.lower()}", limit=8, window_seconds=300):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    admin = await db.scalar(select(Admin).where(Admin.email == email.lower().strip()))
    if not admin or not verify_password(password, admin.password_hash) or not admin.is_active:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    admin.last_login_at = datetime.now(timezone.utc)
    admin.last_login_ip = ip
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="login",
                entity="admin", entity_id=admin.id, request=request)
    await db.commit()
    return admin


def _token(admin: Admin) -> Token:
    token = create_access_token(
        admin.email, admin.role, {"admin_id": admin.id, "name": admin.full_name}
    )
    return Token(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        admin=AdminOut.model_validate(admin),
    )


@router.post("/login", response_model=Token)
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    admin = await _authenticate(db, payload.email, payload.password, request)
    return _token(admin)


@router.post("/token", response_model=Token)
async def login_form(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    admin = await _authenticate(db, form.username, form.password, request)
    return _token(admin)


@router.get("/me", response_model=AdminOut)
async def me(admin: dict = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    row = await db.scalar(select(Admin).where(Admin.email == admin["sub"]))
    if not row:
        raise HTTPException(status_code=404, detail="Admin not found")
    return row


@router.post("/change-password", status_code=204)
async def change_password(
    payload: dict,
    admin: dict = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    old = str(payload.get("old_password") or "")
    new = str(payload.get("new_password") or "")
    if len(new) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")
    row = await db.scalar(select(Admin).where(Admin.email == admin["sub"]))
    if not row or not verify_password(old, row.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    row.password_hash = hash_password(new)
    await audit(db, admin=admin, action="change_password", entity="admin", entity_id=row.id)
    await db.commit()
