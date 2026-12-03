"""FastAPI dependencies: auth, audit logging and request context."""
from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import get_current_admin
from backend.db import get_db
from backend.models import Admin, AuditLog


async def current_admin(
    payload: dict = Depends(get_current_admin),
) -> Admin:
    # The JWT carries the admin id in `sub`.
    return payload  # type: ignore[return-value]


async def db_admin(
    payload: dict = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
) -> Admin:
    admin = await db.scalar(select(Admin).where(Admin.email == payload.get("sub")))
    if not admin or not admin.is_active:
        from fastapi import HTTPException

        raise HTTPException(status_code=401, detail="Admin account disabled")
    return admin


async def audit(
    db: AsyncSession,
    *,
    admin: dict | None,
    action: str,
    entity: str | None = None,
    entity_id: str | int | None = None,
    meta: dict | None = None,
    request: Request | None = None,
) -> None:
    admin_id = None
    if admin:
        admin_id = admin.get("admin_id")
        if admin_id is None and admin.get("sub"):
            admin_id = await db.scalar(select(Admin.id).where(Admin.email == admin["sub"]))
    db.add(
        AuditLog(
            admin_id=admin_id,
            actor=(admin or {}).get("sub"),
            action=action,
            entity=entity,
            entity_id=str(entity_id) if entity_id is not None else None,
            meta=meta,
            ip_address=request.client.host if request and request.client else None,
        )
    )
    await db.flush()
