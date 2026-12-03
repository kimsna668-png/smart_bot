"""Payment verification guardrails: amount checks, webhook idempotency, dev mode."""

from decimal import Decimal

from sqlalchemy import select

from backend.db import SessionLocal
from backend.models import Notification, Order, Payment, PaymentWebhook, Product, User
from backend.payments.aba_payway import CheckResult
from backend.services import cart as cart_service
from backend.services import orders as order_service
from backend.services import payments as payment_service
from backend.services.customers import get_or_create_user


async def _make_pending_order(db, telegram_id: int, sku: str = "ELEC-HEAD-001", qty: int = 1):
    user, _ = await get_or_create_user(
        db, telegram_id, username=f"pay{telegram_id}", first_name="Pay Tester", language="en"
    )
    product = await db.scalar(select(Product).where(Product.sku == sku))
    await cart_service.add_item(db, user, product, qty)
    order = await order_service.create_order(
        db,
        user,
        order_service.CheckoutData(
            customer_name="Pay Tester", phone="010999888",
            address_line="9 Street 9", province="Phnom Penh", currency="USD",
        ),
    )
    payment = await payment_service.create_payment(db, order)
    return user, order, payment


async def test_dev_verification_never_marks_paid():
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000001)
        result = await payment_service.verify_payment(db, payment)
        assert result == "PENDING"
        await db.rollback()


async def test_amount_mismatch_blocks_settlement():
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000002)
        wrong = CheckResult(
            approved=True, paid=True, status="APPROVED",
            tran_id=payment.tran_id,
            amount=Decimal(payment.amount) - Decimal("5.00"),
            currency=payment.currency, apv="APV123", raw={"mock": True},
        )
        result = await payment_service._apply_result(db, order, payment, wrong)
        assert result == "AMOUNT_MISMATCH"
        assert payment.status == "pending"
        assert order.status == "waiting_for_payment"
        assert "Amount mismatch" in (payment.failure_reason or "")
        await db.rollback()


async def test_currency_mismatch_blocks_settlement():
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000003)
        wrong = CheckResult(
            approved=True, paid=True, status="APPROVED",
            tran_id=payment.tran_id, amount=Decimal(payment.amount),
            currency="KHR" if payment.currency == "USD" else "USD",
            apv="APV124", raw={"mock": True},
        )
        result = await payment_service._apply_result(db, order, payment, wrong)
        assert result == "CURRENCY_MISMATCH"
        assert payment.status == "pending"
        await db.rollback()


async def test_tran_id_mismatch_blocks_settlement():
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000004)
        wrong = CheckResult(
            approved=True, paid=True, status="APPROVED",
            tran_id="SOME-OTHER-TRAN", amount=Decimal(payment.amount),
            currency=payment.currency, apv="APV125", raw={"mock": True},
        )
        result = await payment_service._apply_result(db, order, payment, wrong)
        assert result == "TRAN_ID_MISMATCH"
        assert payment.status == "pending"
        await db.rollback()


async def test_webhook_is_logged_and_deduplicated():
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000005)
        form = {
            "tran_id": payment.tran_id,
            "status": "APPROVED",
            "amount": str(payment.amount),
            "currency": payment.currency,
        }
        headers = {"content-type": "application/x-www-form-urlencoded"}

        first = await payment_service.process_webhook(db, form, headers)
        assert first["result"] == "PENDING"  # no ABA credentials in test mode
        await db.commit()

        second = await payment_service.process_webhook(db, form, headers)
        assert second["result"] == "duplicate"

        hooks = (await db.scalars(select(PaymentWebhook))).all()
        assert len(hooks) == 1
        assert hooks[0].tran_id == payment.tran_id

        # The callback alone must never mark the order paid without verification.
        order = await order_service.get_order(db, order.id)
        assert order.status != "confirmed"
        assert order.payments[0].status == "pending"
        await db.rollback()


async def test_webhook_unknown_transaction_is_ignored():
    async with SessionLocal() as db:
        result = await payment_service.process_webhook(
            db, {"tran_id": "DOES-NOT-EXIST"}, {"content-type": "application/json"}
        )
        assert result["result"] == "ignored"
        await db.rollback()


async def test_simulate_is_blocked_in_production(monkeypatch):
    async with SessionLocal() as db:
        _user, order, payment = await _make_pending_order(db, 820000006)
        monkeypatch.setattr("backend.services.payments.settings.environment", "production")
        try:
            await payment_service.simulate_success(db, order, "pytest")
        except PermissionError:
            pass
        else:  # pragma: no cover
            raise AssertionError("simulate_success must be blocked in production")
        await db.rollback()
