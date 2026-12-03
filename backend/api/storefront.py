from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db import get_db
from backend.schemas.api import (
    CategoryOut, ProductPage, ProductPublic,
)
from backend.services import catalog
from backend.services import coupons as coupon_service
from backend.services import settings_service

router = APIRouter(prefix="/api", tags=["Storefront"])


@router.get("/categories", response_model=list[CategoryOut])
async def categories(db: AsyncSession = Depends(get_db)):
    return await catalog.list_categories(db)


@router.get("/products", response_model=ProductPage)
async def products(
    page: int = Query(1, ge=1),
    per_page: int = Query(12, ge=1, le=60),
    category_id: int | None = None,
    search: str | None = None,
    featured: bool | None = None,
    sort: str = Query("newest", pattern="^(newest|price_asc|price_desc|popular)$"),
    db: AsyncSession = Depends(get_db),
):
    result = await catalog.list_products(
        db, category_id=category_id, search=search, page=page,
        per_page=per_page, featured=featured, sort=sort,
    )
    return ProductPage(
        items=[ProductPublic.model_validate(p) for p in result.items],
        total=result.total, page=result.page, per_page=result.per_page, pages=result.pages,
    )


@router.get("/products/{product_id}", response_model=ProductPublic)
async def product_detail(product_id: int, db: AsyncSession = Depends(get_db)):
    product = await catalog.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/promotions")
async def promotions(db: AsyncSession = Depends(get_db)):
    rows = await coupon_service.active_promotions(db)
    return [
        {
            "code": c.code, "description": c.description, "type": c.coupon_type,
            "value": float(c.value), "min_subtotal": float(c.min_subtotal),
            "expires_at": c.expires_at,
        }
        for c in rows
    ]


@router.get("/settings/public")
async def public_settings(db: AsyncSession = Depends(get_db)):
    return await settings_service.public_settings(db)
