from __future__ import annotations

import io
from datetime import date, datetime, time, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.core.config import settings
from backend.core.enums import OrderStatus, PaymentStatus
from backend.db import get_db
from backend.models import Admin, Order, Payment, User
from backend.schemas.api import (
    DeliveryUpdate, OrderOut, OrderPage, OrderStatusUpdate, PaymentOut,
)
from backend.services import notifications, orders as order_service, payments as payment_service

router = APIRouter(prefix="/api/admin/orders", tags=["Admin · Orders"])


def _order_out(order: Order) -> OrderOut:
    return OrderOut.model_validate(order)


async def _notify_status(db: AsyncSession, order: Order, status: OrderStatus) -> None:
    user = await db.get(User, order.user_id)
    if not user:
        return
    if status == OrderStatus.CONFIRMED:
        await notifications.notify_order(db, user, "order_confirmed", order)
    elif status == OrderStatus.SHIPPING:
        await notifications.notify_order(
            db, user, "order_shipped", order,
            {"courier": order.delivery.courier if order.delivery else "", "tracking": order.delivery.tracking_number if order.delivery else ""},
        )
    elif status == OrderStatus.COMPLETED:
        await notifications.notify_order(db, user, "order_completed", order)
    elif status == OrderStatus.CANCELLED:
        await notifications.notify_order(db, user, "order_cancelled", order)
        await notifications.alert_admins(
            "cancelled_admin",
            notifications.build_message("cancelled_admin", "en", order, {"reason": order.cancel_reason or ""}),
            order=order,
        )


@router.get("", response_model=OrderPage)
async def list_orders(
    page: int = 1,
    per_page: int = 20,
    status: str | None = None,
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    start = datetime.combine(date_from, time.min, tzinfo=timezone.utc) if date_from else None
    end = datetime.combine(date_to, time.max, tzinfo=timezone.utc) if date_to else None
    rows, total = await order_service.admin_list(
        db, status=status, search=search, date_from=start, date_to=end,
        page=page, per_page=per_page,
    )
    pages = max(1, (total + per_page - 1) // per_page)
    return OrderPage(
        items=[_order_out(o) for o in rows], total=total, page=page,
        per_page=per_page, pages=pages,
    )


@router.get("/export")
async def export_orders(
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    rows, _total = await order_service.admin_list(db, status=status, page=1, per_page=5000)
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Orders"
    headers = [
        "Order #", "Date", "Status", "Customer", "Phone", "Province",
        "Items", "Subtotal", "Discount", "Delivery", "Total", "Currency", "Payment",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F766E")
    for o in rows:
        ws.append([
            o.order_number, o.created_at.strftime("%Y-%m-%d %H:%M"), o.status,
            o.customer_name, o.phone, o.province or "",
            "; ".join(f"{i.product_name} x{i.quantity}" for i in o.items),
            float(o.subtotal), float(o.discount_total), float(o.delivery_fee),
            float(o.total), o.currency,
            o.payments[0].status if o.payments else "",
        ])
    widths = [20, 18, 20, 24, 16, 16, 45, 10, 10, 10, 10, 10, 12]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="smartshop-orders.xlsx"'},
    )


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(order_id: int, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    order = await order_service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return _order_out(order)


@router.patch("/{order_id}/status", response_model=OrderOut)
async def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    order = await order_service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        order = await order_service.update_status(
            db, order, payload.status, note=payload.note, reason=payload.reason,
            courier=payload.courier, tracking=payload.tracking_number,
        )
    except order_service.OrderError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    await _notify_status(db, order, OrderStatus(payload.status))
    await audit(
        db, admin={"sub": admin.email, "admin_id": admin.id}, action="order.status",
        entity="order", entity_id=order.id,
        meta={"status": payload.status, "tracking": payload.tracking_number}, request=request,
    )
    await db.commit()
    order = await order_service.get_order(db, order_id)
    return _order_out(order)


@router.patch("/{order_id}/delivery", response_model=OrderOut)
async def update_delivery(
    order_id: int,
    payload: DeliveryUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    order = await order_service.get_order(db, order_id)
    if not order or not order.delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(order.delivery, key, value)
    if payload.status == "delivered":
        order.delivery.delivered_at = datetime.now(timezone.utc)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="delivery.update",
                entity="order", entity_id=order.id, meta=changes, request=request)
    await db.commit()
    return _order_out(await order_service.get_order(db, order_id))


@router.post("/{order_id}/verify-payment")
async def verify_order_payment(
    order_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(db_admin)
):
    order = await order_service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    result = await payment_service.verify_order(db, order)
    await db.commit()
    return {"result": result}


@router.post("/{order_id}/retry-payment", response_model=PaymentOut)
async def retry_payment(
    order_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(db_admin)
):
    order = await order_service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {OrderStatus.PENDING, OrderStatus.WAITING_FOR_PAYMENT, OrderStatus.PAYMENT_FAILED}:
        raise HTTPException(status_code=409, detail="Order is not awaiting payment")
    try:
        payment = await payment_service.create_payment(db, order, force_new=True)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Payment provider error: {exc}")
    await db.commit()
    return PaymentOut.model_validate(payment)


@router.post("/{order_id}/simulate-payment")
async def simulate_payment(
    order_id: int, db: AsyncSession = Depends(get_db), admin: Admin = Depends(db_admin)
):
    order = await order_service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if settings.environment.lower() == "production":
        raise HTTPException(status_code=403, detail="Simulation disabled in production")
    try:
        payment = await payment_service.simulate_success(db, order, admin.email)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not payment:
        raise HTTPException(status_code=409, detail="No pending payment")
    await db.commit()
    return {"result": "PAID", "tran_id": payment.tran_id}
