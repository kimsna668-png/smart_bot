"""Cart pricing, coupon math and order lifecycle tests (service layer)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from backend.db import SessionLocal
from backend.models import Coupon, Notification, Product, User
from backend.services import cart as cart_service
from backend.services import orders as order_service
from backend.services import payments as payment_service
from backend.services.customers import get_or_create_user


async def _user(db, telegram_id: int) -> User:
    user, _ = await get_or_create_user(
        db, telegram_id, username=f"user{telegram_id}", first_name="Test", language="en"
    )
    await db.flush()
    return user


async def _product(db, sku: str) -> Product:
    return await db.scalar(select(Product).where(Product.sku == sku))


async def test_cart_totals_with_percent_coupon():
    async with SessionLocal() as db:
        user = await _user(db, 810000001)
        product = await _product(db, "ELEC-HEAD-001")
        _item, error = await cart_service.add_item(db, user, product, 2)
        assert error is None

        cart = await cart_service.get_cart(db, user)
        totals = await cart_service.calculate_totals(db, cart)
        assert totals.subtotal == Decimal("138.00")
        assert totals.delivery_fee == Decimal("0.00")  # over free-delivery threshold
        assert totals.total == Decimal("138.00")

        coupon, error = await cart_service.apply_coupon(db, user, "WELCOME10")
        assert coupon is not None and error is None
        cart = await cart_service.get_cart(db, user)
        totals = await cart_service.calculate_totals(db, cart)
        assert totals.discount == Decimal("13.80")
        assert totals.total == Decimal("124.20")
        await db.rollback()


async def test_cart_respects_stock_and_quantity():
    async with SessionLocal() as db:
        user = await _user(db, 810000002)
        product = await _product(db, "ELEC-WATCH-002")
        _item, error = await cart_service.add_item(db, user, product, 50)
        assert error is not None and "stock" in error.lower()

        _item, error = await cart_service.add_item(db, user, product, 2)
        assert error is None
        cart = await cart_service.get_cart(db, user)
        item = await cart_service.get_item(db, cart, product.id)
        assert item.quantity == 2
        _item, error = await cart_service.update_quantity(db, user, product.id, 0)
        assert error is None
        cart = await cart_service.get_cart(db, user)
        assert await cart_service.get_item(db, cart, product.id) is None
        await db.rollback()


async def test_fixed_coupon_minimum_spend():
    async with SessionLocal() as db:
        user = await _user(db, 810000003)
        product = await _product(db, "FASH-SHIRT-003")  # 19.90
        await cart_service.add_item(db, user, product, 1)
        _coupon, error = await cart_service.apply_coupon(db, user, "KHQR5")
        assert error is not None  # $5 off needs $40+ subtotal

        product = await _product(db, "ELEC-HEAD-001")
        await cart_service.add_item(db, user, product, 1)
        _coupon, error = await cart_service.apply_coupon(db, user, "KHQR5")
        assert error is None
        cart = await cart_service.get_cart(db, user)
        totals = await cart_service.calculate_totals(db, cart)
        assert totals.discount == Decimal("5.00")
        await db.rollback()


async def test_order_creation_and_duplicate_settlement_is_idempotent():
    async with SessionLocal() as db:
        user = await _user(db, 810000010)
        product = await _product(db, "HOME-COFFEE-004")
        stock_before = product.stock_quantity
        await cart_service.add_item(db, user, product, 2)
        await db.flush()

        order = await order_service.create_order(
            db,
            user,
            order_service.CheckoutData(
                customer_name="Sokha Test",
                phone="012345678",
                address_line="12 Street 240",
                province="Phnom Penh",
                currency="USD",
            ),
        )
        assert order.status == "pending"
        assert order.subtotal == Decimal("76.00")
        assert order.total == Decimal("76.00")  # 38*2, free delivery over $50

        payment = await payment_service.create_payment(db, order)
        assert payment.status == "pending"
        assert Decimal(payment.amount) == order.total
        assert payment.qr_image_url and payment.qr_image_url.endswith(".png")

        settled = await payment_service.simulate_success(db, order, "pytest")
        assert settled is not None
        await db.commit()

        order = await order_service.get_order(db, order.id)
        assert order.status == "confirmed"
        assert order.paid_at is not None
        product = await _product(db, "HOME-COFFEE-004")
        assert product.stock_quantity == stock_before - 2
        assert product.sold_count >= 2

        assert order.payments[0].status == "paid"
        assert order.delivery is not None
        notes = await db.scalar(
            select(func.count()).select_from(Notification).where(Notification.user_id == user.id)
        )
        assert notes >= 1

        # A second settlement attempt must not deduct stock twice.
        again = await payment_service.simulate_success(db, order, "pytest")
        assert again is None
        await db.commit()
        product = await _product(db, "HOME-COFFEE-004")
        assert product.stock_quantity == stock_before - 2

        # Cleanup so later tests see normal stock levels.
        await order_service.update_status(
            db, order, "cancelled", force=True, reason="pytest cleanup"
        )
        await db.commit()


async def test_khr_payment_amount_conversion():
    async with SessionLocal() as db:
        user = await _user(db, 810000011)
        product = await _product(db, "DIGI-EBOOK-006")
        await cart_service.add_item(db, user, product, 1)
        order = await order_service.create_order(
            db,
            user,
            order_service.CheckoutData(
                customer_name="Digital Buyer", phone="098765432", currency="KHR"
            ),
        )
        assert order.currency == "KHR"
        payment = await payment_service.create_payment(db, order)
        assert payment.currency == "KHR"
        # 8.00 USD * 4100 = 32800 KHR, no delivery for digital goods.
        assert int(Decimal(payment.amount)) == 32800
        await db.rollback()


async def test_invalid_transition_is_rejected():
    async with SessionLocal() as db:
        user = await _user(db, 810000012)
        product = await _product(db, "BEAUTY-KIT-005")
        await cart_service.add_item(db, user, product, 1)
        order = await order_service.create_order(
            db,
            user,
            order_service.CheckoutData(
                customer_name="Transition Tester", phone="011222333",
                address_line="1 Street", province="Kandal",
            ),
        )
        with pytest.raises(order_service.OrderError):
            await order_service.update_status(db, order, "shipping")
        await db.rollback()
