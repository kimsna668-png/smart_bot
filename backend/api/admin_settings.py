from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.core.config import settings
from backend.db import get_db
from backend.models import Admin
from backend.schemas.api import SettingsUpdate
from backend.services import settings_service

router = APIRouter(prefix="/api/admin/settings", tags=["Admin · Settings"])

EDITABLE = {
    "store_name", "store_logo", "store_phone", "store_email", "store_address",
    "support_telegram", "default_currency", "khr_exchange_rate", "delivery_fee_usd",
    "free_delivery_threshold", "default_language",
}
SECRET_KEYS = {"aba_merchant_id", "aba_api_key", "bot_token"}


@router.get("")
async def get_settings(db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    values = await settings_service.all_settings(db)
    return {
        "values": values,
        "editable": sorted(EDITABLE),
        "payment_env": {
            # Never return the actual secrets - only whether they are configured.
            "aba_enabled": settings.aba_enabled,
            "merchant_id_configured": bool(settings.aba_merchant_id),
            "api_key_configured": bool(settings.aba_api_key),
            "environment": settings.aba_env,
        },
    }


@router.put("")
async def update_settings(
    payload: SettingsUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    rejected = [k for k in payload.values if k not in EDITABLE]
    if rejected:
        raise HTTPException(status_code=400, detail=f"Not editable: {', '.join(rejected)}")
    if "default_currency" in payload.values and payload.values["default_currency"] not in {"USD", "KHR"}:
        raise HTTPException(status_code=400, detail="Currency must be USD or KHR")
    for key, value in payload.values.items():
        await settings_service.set_setting(db, key, value)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="settings.update",
                entity="settings", meta={k: v for k, v in payload.values.items()}, request=request)
    await db.commit()
    return {"updated": list(payload.values.keys()), "values": await settings_service.all_settings(db)}
