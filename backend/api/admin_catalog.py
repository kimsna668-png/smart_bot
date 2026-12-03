from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import audit, db_admin
from backend.core.config import settings
from backend.core.enums import ProductStatus
from backend.db import get_db
from backend.models import Admin, Category, Product, ProductImage
from backend.schemas.api import (
    CategoryCreate, CategoryOut, CategoryUpdate, ProductAdmin, ProductCreate,
    ProductUpdate,
)
from backend.services import catalog
from backend.services.customers import slugify

router = APIRouter(prefix="/api/admin", tags=["Admin · Catalog"])

ALLOWED_IMAGES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


async def _unique_slug(db: AsyncSession, model, base: str) -> str:
    slug = slugify(base)
    candidate = slug
    n = 2
    while await db.scalar(select(func.count()).select_from(model).where(model.slug == candidate)):
        candidate = f"{slug}-{n}"
        n += 1
    return candidate


# ----------------------------------------------------------------- categories
@router.get("/categories", response_model=list[CategoryOut])
async def admin_categories(db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    return await catalog.list_categories(db, active_only=False)


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(
    payload: CategoryCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    slug = payload.slug or await _unique_slug(db, Category, payload.name)
    category = Category(**payload.model_dump(exclude={"slug"}), slug=slug)
    db.add(category)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="category.create",
                entity="category", meta={"name": payload.name}, request=request)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Category slug already exists")
    await db.refresh(category)
    return category


@router.patch("/categories/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    payload: CategoryUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    category = await db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(category, key, value)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="category.update",
                entity="category", entity_id=category_id, request=request)
    await db.commit()
    await db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(
    category_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    category = await db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    in_use = await db.scalar(
        select(func.count()).select_from(Product).where(Product.category_id == category_id)
    )
    if in_use:
        raise HTTPException(status_code=409, detail="Category still has products")
    await db.delete(category)
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="category.delete",
                entity="category", entity_id=category_id, request=request)
    await db.commit()


# ------------------------------------------------------------------- products
@router.get("/products")
async def admin_products(
    page: int = 1,
    per_page: int = 20,
    search: str | None = None,
    category_id: int | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    result = await catalog.list_products(
        db, page=page, per_page=per_page, search=search, category_id=category_id,
        include_inactive=True, sort="newest",
    )
    items = result.items
    if status:
        items = [p for p in items if p.status == status]
    return {
        "items": [ProductAdmin.model_validate(p) for p in items],
        "total": result.total, "page": result.page, "pages": result.pages,
    }


@router.post("/products", response_model=ProductAdmin, status_code=201)
async def create_product(
    payload: ProductCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    if payload.discount_price is not None and payload.discount_price > payload.price:
        raise HTTPException(status_code=400, detail="Discount price cannot exceed price")
    if payload.stock_quantity < 0:
        raise HTTPException(status_code=400, detail="Stock cannot be negative")
    slug = await _unique_slug(db, Product, payload.name)
    data = payload.model_dump(exclude={"images"})
    product = Product(**data, slug=slug)
    db.add(product)
    await db.flush()
    for i, url in enumerate(payload.images[:8]):
        db.add(ProductImage(product_id=product.id, url=url, sort_order=i))
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="product.create",
                entity="product", entity_id=product.id, meta={"sku": product.sku}, request=request)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="SKU or slug already exists")
    return await catalog.get_product(db, product.id, include_inactive=True)


@router.get("/products/{product_id}", response_model=ProductAdmin)
async def admin_product(product_id: int, db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin)):
    product = await catalog.get_product(db, product_id, include_inactive=True)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.patch("/products/{product_id}", response_model=ProductAdmin)
async def update_product(
    product_id: int,
    payload: ProductUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    changes = payload.model_dump(exclude_unset=True)
    if "discount_price" in changes and changes["discount_price"] is not None:
        price = changes.get("price", product.price)
        if changes["discount_price"] > price:
            raise HTTPException(status_code=400, detail="Discount price cannot exceed price")
    for key, value in changes.items():
        setattr(product, key, value)
    if "name" in changes and changes["name"]:
        product.slug = await _unique_slug(db, Product, changes["name"])
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="product.update",
                entity="product", entity_id=product_id, meta=changes, request=request)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="SKU or slug already exists")
    return await catalog.get_product(db, product_id, include_inactive=True)


@router.delete("/products/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    # Soft delete keeps order history intact.
    product.status = ProductStatus.ARCHIVED
    product.is_featured = False
    await audit(db, admin={"sub": admin.email, "admin_id": admin.id}, action="product.archive",
                entity="product", entity_id=product_id, request=request)
    await db.commit()


@router.post("/products/{product_id}/images", response_model=ProductAdmin)
async def add_image(
    product_id: int,
    payload: dict,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(db_admin),
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    url = str(payload.get("url") or "").strip()
    if not url.startswith(("http://", "https://", "/uploads/")):
        raise HTTPException(status_code=400, detail="Image URL must be http(s) or /uploads path")
    count = await db.scalar(
        select(func.count()).select_from(ProductImage).where(ProductImage.product_id == product_id)
    )
    if (count or 0) >= 8:
        raise HTTPException(status_code=400, detail="Maximum 8 images per product")
    db.add(ProductImage(product_id=product_id, url=url, sort_order=int(count or 0)))
    await db.commit()
    return await catalog.get_product(db, product_id, include_inactive=True)


@router.delete("/products/{product_id}/images/{image_id}", status_code=204)
async def delete_image(
    product_id: int, image_id: int, db: AsyncSession = Depends(get_db),
    _: Admin = Depends(db_admin),
):
    image = await db.get(ProductImage, image_id)
    if not image or image.product_id != product_id:
        raise HTTPException(status_code=404, detail="Image not found")
    await db.delete(image)
    await db.commit()


# -------------------------------------------------------------------- uploads
@router.post("/uploads", status_code=201)
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    _: Admin = Depends(db_admin),
):
    if file.content_type not in ALLOWED_IMAGES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, WebP or GIF images are allowed")
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Image exceeds {settings.max_upload_mb} MB")
    folder = settings.upload_path / "products"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ALLOWED_IMAGES[file.content_type]}"
    (folder / name).write_bytes(data)
    return {"url": f"/uploads/products/{name}", "size": len(data)}


@router.get("/audit-logs")
async def audit_logs(
    db: AsyncSession = Depends(get_db), _: Admin = Depends(db_admin), limit: int = 100
):
    from backend.models import AuditLog

    rows = (
        await db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
    ).all()
    return [
        {
            "id": r.id, "actor": r.actor, "action": r.action, "entity": r.entity,
            "entity_id": r.entity_id, "meta": r.meta, "ip": r.ip_address, "at": r.created_at,
        }
        for r in rows
    ]
