"""Authentication and public storefront tests."""

import pytest


async def test_health(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["aba_enabled"] is False


async def test_login_success_and_me(client, auth):
    response = await client.get("/api/auth/me", headers=auth)
    assert response.status_code == 200
    assert response.json()["email"] == "admin@test.local"


async def test_login_rejects_bad_password(client):
    response = await client.post(
        "/api/auth/login",
        json={"email": "admin@test.local", "password": "wrong-password"},
    )
    assert response.status_code == 401


async def test_protected_endpoint_requires_token(client):
    assert (await client.get("/api/admin/products")).status_code == 401


async def test_products_and_categories(client):
    categories = await client.get("/api/categories")
    assert categories.status_code == 200
    assert len(categories.json()) == 4

    products = await client.get("/api/products", params={"per_page": 50})
    assert products.status_code == 200
    body = products.json()
    assert body["total"] == 6
    first = body["items"][0]
    for key in ("id", "name", "sku", "effective_price", "in_stock", "images"):
        assert key in first
    assert first["effective_price"] is not None


async def test_product_search_and_404(client):
    found = await client.get("/api/products", params={"search": "headphones"})
    assert found.status_code == 200
    assert found.json()["total"] >= 1
    missing = await client.get("/api/products/999999")
    assert missing.status_code == 404


async def test_promotions_and_public_settings(client):
    promos = await client.get("/api/promotions")
    assert promos.status_code == 200
    assert {p["code"] for p in promos.json()} >= {"WELCOME10", "KHQR5"}

    public = await client.get("/api/settings/public")
    assert public.status_code == 200
    assert "store_name" in public.json()
