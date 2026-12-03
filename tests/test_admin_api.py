"""Admin API tests covering catalogue, orders, payments, coupons, settings."""

from decimal import Decimal

from sqlalchemy import select

from backend.db import SessionLocal
from backend.models import Product
from backend.services import cart as cart_service
from backend.services import orders as order_service
from backend.services import payments as payment_service
from backend.services.customers import get_or_create_user


async def _make_order(telegram_id: int, sku: str = "FASH-SHIRT-003", qty: int = 1):
    async with SessionLocal() as db:
        user, _ = await get_or_create_user(
            db, telegram_id, username=f"admin{telegram_id}", first_name="Admin Tester", language="en"
        )
        product = await db.scalar(select(Product).where(Product.sku == sku))
        await cart_service.add_item(db, user, product, qty)
        order = await order_service.create_order(
            db,
            user,
            order_service.CheckoutData(
                customer_name="Admin Tester", phone="015555666",
                address_line="22 Street 22", province="Phnom Penh",
            ),
        )
        payment = await payment_service.create_payment(db, order)
        await db.commit()
        return user.id, order.id, order.order_number, payment.id


async def test_dashboard_overview(client, auth):
    response = await client.get("/api/admin/dashboard", headers=auth)
    assert response.status_code == 200
    body = response.json()
    for key in (
        "total_sales", "today_sales", "total_orders", "total_customers",
        "revenue_series", "top_products", "status_counts", "recent_orders",
    ):
        assert key in body
    assert isinstance(body["revenue_series"], list)


async def test_dashboard_with_recent_orders(client, auth):
    _user_id, order_id, number, _payment_id = await _make_order(830000009)
    response = await client.get("/api/admin/dashboard", headers=auth)
    assert response.status_code == 200, response.text
    recent = response.json()["recent_orders"]
    assert any(o["id"] == order_id and o["user"]["telegram_id"] == 830000009 for o in recent)


async def test_product_crud_and_archive(client, auth):
    payload = {
        "name": "Pytest Widget",
        "sku": "TEST-WIDGET-900",
        "price": "15.00",
        "stock_quantity": 7,
        "product_type": "physical",
        "status": "active",
        "images": ["https://example.com/widget.png"],
    }
    created = await client.post("/api/admin/products", json=payload, headers=auth)
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["images"][0]["url"].endswith("widget.png")

    updated = await client.patch(
        f"/api/admin/products/{product['id']}", json={"stock_quantity": 3}, headers=auth
    )
    assert updated.status_code == 200
    assert updated.json()["stock_quantity"] == 3

    archived = await client.delete(f"/api/admin/products/{product['id']}", headers=auth)
    assert archived.status_code == 204
    fetched = await client.get(f"/api/admin/products/{product['id']}", headers=auth)
    assert fetched.json()["status"] == "archived"


async def test_category_create_and_delete_guard(client, auth):
    created = await client.post(
        "/api/admin/categories", json={"name": "Pytest Category", "icon": "🧪", "is_active": True},
        headers=auth,
    )
    assert created.status_code == 201, created.text
    category = created.json()
    deleted = await client.delete(f"/api/admin/categories/{category['id']}", headers=auth)
    assert deleted.status_code == 204

    in_use = await client.delete("/api/admin/categories/1", headers=auth)
    assert in_use.status_code == 409


async def test_order_lifecycle_via_admin(client, auth):
    _user_id, order_id, number, payment_id = await _make_order(830000001)

    listed = await client.get("/api/admin/orders", params={"search": number}, headers=auth)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["payments"][0]["status"] == "pending"

    # Pending -> shipping is illegal.
    invalid = await client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "shipping"}, headers=auth
    )
    assert invalid.status_code == 409

    # Dev-only simulation settles the payment and confirms the order.
    simulated = await client.post(f"/api/admin/orders/{order_id}/simulate-payment", headers=auth)
    assert simulated.status_code == 200, simulated.text
    assert simulated.json()["result"] == "PAID"

    detail = await client.get(f"/api/admin/orders/{order_id}", headers=auth)
    order = detail.json()
    assert order["status"] == "confirmed"
    assert order["payments"][0]["status"] == "paid"

    processing = await client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "processing"}, headers=auth
    )
    assert processing.status_code == 200
    assert processing.json()["status"] == "processing"

    delivery = await client.patch(
        f"/api/admin/orders/{order_id}/delivery",
        json={"courier": "J&T Express", "tracking_number": "JT123456"},
        headers=auth,
    )
    assert delivery.status_code == 200
    assert delivery.json()["delivery"]["tracking_number"] == "JT123456"

    exported = await client.get("/api/admin/orders/export", headers=auth)
    assert exported.status_code == 200
    assert "spreadsheetml" in exported.headers["content-type"]
    assert exported.content[:2] == b"PK"


async def test_payment_list_and_verify(client, auth):
    _user_id, order_id, _number, payment_id = await _make_order(830000002)

    listed = await client.get("/api/admin/payments", params={"status": "pending"}, headers=auth)
    assert listed.status_code == 200
    body = listed.json()
    assert body["counts"]["pending"] >= 1

    detail = await client.get(f"/api/admin/payments/{payment_id}", headers=auth)
    assert detail.status_code == 200
    assert detail.json()["tran_id"]

    verified = await client.post(f"/api/admin/payments/{payment_id}/verify", headers=auth)
    assert verified.status_code == 200
    assert verified.json()["result"] in {"PENDING", "PAID", "VERIFY_ERROR"}

    report = await client.get("/api/admin/payments/daily-report", headers=auth)
    assert report.status_code == 200
    assert isinstance(report.json(), list)


async def test_customers_list_and_detail(client, auth):
    user_id, order_id, _number, _payment_id = await _make_order(830000003)

    listed = await client.get("/api/admin/customers", params={"search": "830000003"}, headers=auth)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1

    detail = await client.get(f"/api/admin/customers/{user_id}", headers=auth)
    assert detail.status_code == 200
    body = detail.json()
    assert body["customer"]["total_orders"] >= 1
    assert any(o["id"] == order_id for o in body["orders"])

    blocked = await client.patch(
        f"/api/admin/customers/{user_id}", json={"is_blocked": True}, headers=auth
    )
    assert blocked.status_code == 200
    assert blocked.json()["customer"]["is_blocked"] is True


async def test_coupon_crud(client, auth):
    created = await client.post(
        "/api/admin/coupons",
        json={
            "code": "PYTEST15", "description": "Pytest coupon", "coupon_type": "percent",
            "value": "15", "min_subtotal": "10", "per_user_limit": 2, "is_active": True,
        },
        headers=auth,
    )
    assert created.status_code == 201, created.text
    coupon = created.json()
    assert coupon["code"] == "PYTEST15"

    duplicate = await client.post(
        "/api/admin/coupons",
        json={"code": "PYTEST15", "coupon_type": "percent", "value": "5"},
        headers=auth,
    )
    assert duplicate.status_code == 409

    patched = await client.patch(
        f"/api/admin/coupons/{coupon['id']}", json={"is_active": False}, headers=auth
    )
    assert patched.status_code == 200
    assert patched.json()["is_active"] is False

    removed = await client.delete(f"/api/admin/coupons/{coupon['id']}", headers=auth)
    assert removed.status_code == 204


async def test_settings_are_editable_but_secrets_are_not(client, auth):
    current = await client.get("/api/admin/settings", headers=auth)
    assert current.status_code == 200
    body = current.json()
    assert "store_name" in body["editable"]
    assert "values" in body
    assert not any("aba_api_key" in key for key in body["values"])

    updated = await client.put(
        "/api/admin/settings",
        json={"values": {"store_name": "Pytest Shop", "default_currency": "USD"}},
        headers=auth,
    )
    assert updated.status_code == 200
    assert updated.json()["values"]["store_name"] == "Pytest Shop"

    rejected = await client.put(
        "/api/admin/settings",
        json={"values": {"aba_api_key": "should-not-save"}},
        headers=auth,
    )
    assert rejected.status_code == 400


async def test_audit_log_records_admin_actions(client, auth):
    response = await client.get("/api/admin/audit-logs", headers=auth)
    assert response.status_code == 200
    actions = {row["action"] for row in response.json()}
    assert "login" in actions
    assert "settings.update" in actions
