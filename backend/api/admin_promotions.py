from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.db import get_db
from backend.models import Admin, Coupon, CouponUsage
from backend.schemas.api import CouponCreate, CouponOut, CouponUpdate

router = APIRouter(prefix="/api/admin/coupons", tags=["Admin · Promotions"])


@router.get("", response_model=list[CouponOut])
async def list_coupons(db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    rows = (await db.scalars(select(Coupon).order_by(Coupon.created_at.desc()))).all()
    return list(rows)


@router.post("", response_model=CouponOut, status_code=201)
async def create_coupon(
    payload: CouponCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    if payload.coupon_type == "percent" and payload.value > 100:
        raise HTTPException(status_code=400, detail="Percentage discount cannot exceed 100")
    data = payload.model_dump()
    data["code"] = payload.code.strip().upper()
    coupon = Coupon(**data)
    db.add(coupon)
    try:
        await db.flush()
        await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="coupon.create",
                    entity="coupon", meta={"code": coupon.code}, request=request)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Coupon code already exists")
    await db.refresh(coupon)
    return coupon


@router.patch("/{coupon_id}", response_model=CouponOut)
async def update_coupon(
    coupon_id: int,
    payload: CouponUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    coupon = await db.get(Coupon, coupon_id)
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(coupon, key, value)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="coupon.update",
                entity="coupon", entity_id=coupon_id, request=request)
    await db.commit()
    await db.refresh(coupon)
    return coupon


@router.delete("/{coupon_id}", status_code=204)
async def delete_coupon(
    coupon_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    coupon = await db.get(Coupon, coupon_id)
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    used = await db.scalar(
        select(func.count()).select_from(CouponUsage).where(CouponUsage.coupon_id == coupon_id)
    )
    if used:
        coupon.is_active = False
    else:
        await db.delete(coupon)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="coupon.disable",
                entity="coupon", entity_id=coupon_id, request=request)
    await db.commit()
