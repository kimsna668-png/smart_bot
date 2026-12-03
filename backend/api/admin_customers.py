from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.db import get_db
from backend.models import Admin
from backend.schemas.api import CustomerPage, CustomerUpdate
from backend.services import customers as customer_service
from backend.services import reports

router = APIRouter(prefix="/api/admin", tags=["Admin · Customers & Reports"])


@router.get("/customers", response_model=CustomerPage)
async def list_customers(
    page: int = 1,
    per_page: int = 20,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    return await customer_service.list_customers(db, search=search, page=page, per_page=per_page)


@router.get("/customers/{user_id}")
async def customer_detail(
    user_id: int, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)
):
    data = await customer_service.get_customer(db, user_id)
    if not data:
        raise HTTPException(status_code=404, detail="Customer not found")
    return data


@router.patch("/customers/{user_id}")
async def update_customer(
    user_id: int,
    payload: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    detail = await customer_service.get_customer(db, user_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Customer not found")
    from backend.models import User

    user = await db.get(User, user_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="customer.update",
                entity="user", entity_id=user_id, meta=payload.model_dump(exclude_unset=True))
    await db.commit()
    return await customer_service.get_customer(db, user_id)


@router.get("/dashboard")
async def dashboard(
    days: int = Query(14, ge=7, le=90),
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    data = await reports.overview(db, days=days)
    return data.model_dump()


@router.get("/reports/monthly")
async def monthly(db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    return {"months": await reports.monthly_revenue(db)}
