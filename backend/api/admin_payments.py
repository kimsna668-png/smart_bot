from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.api.deps import audit, db_admin
from backend.core.enums import PaymentStatus
from backend.db import get_db
from backend.models import Admin, Order, Payment
from backend.payments.aba_payway import AbaPaywayError
from backend.schemas.api import PaymentOut, RefundRequest
from backend.services import payments as payment_service

router = APIRouter(prefix="/api/admin/payments", tags=["Admin · Payments"])


def _payment_dict(p: Payment) -> dict:
    data = PaymentOut.model_validate(p).model_dump()
    data["order_number"] = p.order.order_number if p.order else None
    data["order_id"] = p.order_id
    data["customer_name"] = p.order.customer_name if p.order else None
    return data


@router.get("")
async def list_payments(
    page: int = 1,
    per_page: int = 20,
    status: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    filters = []
    if status:
        filters.append(Payment.status == status)
    if search:
        term = f"%{search.strip()}%"
        filters.append(Payment.tran_id.ilike(term) | Payment.apv.ilike(term))
    count_q = select(func.count()).select_from(Payment)
    q = select(Payment).options(selectinload(Payment.order))
    if filters:
        q = q.where(*filters)
        count_q = count_q.where(*filters)
    total = await db.scalar(count_q) or 0
    rows = (
        await db.scalars(
            q.order_by(Payment.created_at.desc())
            .offset((max(1, page) - 1) * per_page)
            .limit(per_page)
        )
    ).all()
    return {
        "items": [_payment_dict(p) for p in rows],
        "total": int(total), "page": page,
        "pages": max(1, (int(total) + per_page - 1) // per_page),
        "counts": {
            s: (await db.scalar(select(func.count()).select_from(Payment).where(Payment.status == s))) or 0
            for s in PaymentStatus
        },
    }


@router.get("/daily-report")
async def daily_report(days: int = 14, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    start = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        await db.scalars(
            select(Payment).where(Payment.status == PaymentStatus.PAID, Payment.paid_at >= start)
        )
    ).all()
    buckets: dict[str, dict[str, float]] = {}
    for p in rows:
        if not p.paid_at:
            continue
        key = p.paid_at.strftime("%Y-%m-%d")
        b = buckets.setdefault(key, {"amount": 0.0, "count": 0})
        b["amount"] += float(p.amount_usd)
        b["count"] += 1
    return [{"date": k, **v} for k, v in sorted(buckets.items())]


@router.get("/{payment_id}")
async def get_payment(payment_id: int, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    payment = await db.scalar(
        select(Payment).options(selectinload(Payment.order)).where(Payment.id == payment_id)
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    data = _payment_dict(payment)
    data["raw_response"] = payment.raw_response
    return data


@router.post("/{payment_id}/verify")
async def verify_payment(payment_id: int, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    payment = await db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    result = await payment_service.verify_payment(db, payment)
    await db.commit()
    return {"result": result, "payment": PaymentOut.model_validate(await db.get(Payment, payment_id))}


@router.post("/{payment_id}/refund")
async def refund_payment(
    payment_id: int,
    payload: RefundRequest,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    payment = await db.scalar(
        select(Payment).options(selectinload(Payment.order)).where(Payment.id == payment_id)
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    try:
        result = await payment_service.refund_payment(
            db, payment, payload.amount, actor=admin.email
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except AbaPaywayError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="payment.refund",
                entity="payment", entity_id=payment.id, meta=result)
    await db.commit()
    return result
