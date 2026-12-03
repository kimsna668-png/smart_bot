"""Initial data: admin account, categories, demo products, coupon and settings."""
from __future__ import annotations

import asyncio
from decimal import Decimal

from sqlalchemy import func, select

from backend.core.config import settings
from backend.core.security import hash_password
from backend.db import SessionLocal, init_db
from backend.models import Admin, Category, Coupon, Product, ProductImage, Setting, User


DEFAULT_SETTINGS = [
    ("store_name", settings.store_name, "general", False),
    ("store_logo", "", "general", False),
    ("store_phone", "+855 12 345 678", "contact", False),
    ("store_email", "support@smartshop.local", "contact", False),
    ("store_address", "Phnom Penh, Cambodia", "contact", False),
    ("support_telegram", "@smartshop_support", "contact", False),
    ("default_currency", settings.store_currency, "payment", False),
    ("khr_exchange_rate", str(settings.khr_exchange_rate), "payment", False),
    ("delivery_fee_usd", str(settings.delivery_fee_usd), "delivery", False),
    ("free_delivery_threshold", "50", "delivery", False),
    ("aba_enabled", "false", "payment", False),
    ("default_language", "en", "general", False),
]


CATEGORIES = [
    ("Electronics", "អេឡិចត្រូនិក", "electronics", "📱", 1),
    ("Fashion", "ម៉ូដ", "fashion", "👕", 2),
    ("Home & Living", "ផ្ទះ និងជីវិត", "home-living", "🏠", 3),
    ("Beauty", "សម្ផស្ស", "beauty", "💄", 4),
]

PRODUCTS = [
    {
        "category": "electronics", "name": "Wireless Noise-Cancelling Headphones",
        "name_km": "កាសឥតខ្សែបំបាត់សំឡេង",
        "sku": "ELEC-HEAD-001", "price": "89.00", "discount": "69.00", "stock": 25,
        "type": "physical", "featured": True,
        "desc": "Premium over-ear headphones with 40h battery, Bluetooth 5.3 and active noise cancellation.",
        "desc_km": "កាសស្តាប់តន្ត្រីគុណភាពខ្ពស់ ជាមួយថ្ម ៤០ ម៉ោង និងបច្ចេកវិទ្យា ANC ។",
        "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=800&q=80",
    },
    {
        "category": "electronics", "name": "Smart Fitness Watch Pro",
        "name_km": "នាឡិកាឆ្លាតវៃ",
        "sku": "ELEC-WATCH-002", "price": "120.00", "discount": None, "stock": 12,
        "type": "physical", "featured": True,
        "desc": "AMOLED display, heart-rate and SpO2 monitoring, 14-day battery, IP68 water resistant.",
        "desc_km": "អេក្រង់ AMOLED វាស់ចង្វាក់បេះដូង និងអុកស៊ីសែន ថ្មបាន ១៤ ថ្ងៃ ។",
        "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&q=80",
    },
    {
        "category": "fashion", "name": "Classic Khmer Cotton Shirt",
        "name_km": "អាវពត់ខ្លួនកប្បាស",
        "sku": "FASH-SHIRT-003", "price": "24.50", "discount": "19.90", "stock": 60,
        "type": "physical", "featured": False,
        "desc": "Breathable 100% cotton shirt, hand-finished in Phnom Penh. Sizes M–XXL.",
        "desc_km": "អាវកប្បាស ១០០% ដកដង្ហើមស្រួល ផលិតនៅភ្នំពេញ ។",
        "image": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=800&q=80",
    },
    {
        "category": "home-living", "name": "Ceramic Pour-Over Coffee Set",
        "name_km": "សំណុំឆុងកាហ្វេសេរ៉ាមិច",
        "sku": "HOME-COFFEE-004", "price": "38.00", "discount": None, "stock": 18,
        "type": "physical", "featured": False,
        "desc": "Hand-glazed ceramic dripper, server and two cups. Dishwasher safe.",
        "desc_km": "សំណុំឆុងកាហ្វេសេរ៉ាមិច ធ្វើដោយដៃ រួមទាំងកែវពីរ ។",
        "image": "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=800&q=80",
    },
    {
        "category": "beauty", "name": "Botanical Skin Care Kit",
        "name_km": "ឈុតថែរក្សាស្បែករុក្ខជាតិ",
        "sku": "BEAUTY-KIT-005", "price": "45.00", "discount": "36.00", "stock": 30,
        "type": "physical", "featured": True,
        "desc": "Cleanser, toner and moisturiser made with Cambodian botanicals. Suitable for all skin types.",
        "desc_km": "ឈុតថែរក្សាស្បែកពីរុក្ខជាតិខ្មែរ សមស្របសម្រាប់ស្បែកគ្រប់ប្រភេទ ។",
        "image": "https://images.unsplash.com/photo-1556228720-195a672e8a03?w=800&q=80",
    },
    {
        "category": "electronics", "name": "eBook: Mastering Digital Marketing",
        "name_km": "សៀវភៅឌីជីថល៖ ជំនាញទីផ្សារឌីជីថល",
        "sku": "DIGI-EBOOK-006", "price": "12.00", "discount": "8.00", "stock": 0,
        "type": "digital", "featured": False,
        "desc": "Instant-download PDF guide (120 pages) with practical Cambodian market case studies.",
        "desc_km": "សៀវភៅ PDF ទាញយកភ្លាមៗ ជាមួយករណីសិក្សាទីផ្សារកម្ពុជា ។",
        "image": "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=800&q=80",
        "digital_file_url": "https://example.com/files/digital-marketing.pdf",
    },
]


async def seed(reset: bool = False) -> None:
    if reset or settings.environment.lower() != "production":
        # Local/dev convenience. In production the entrypoint runs Alembic
        # before this script, so the schema already exists.
        await init_db(drop=reset)
    async with SessionLocal() as db:
        admin_count = await db.scalar(select(func.count()).select_from(Admin))
        if not admin_count:
            db.add(
                Admin(
                    email=settings.admin_email.lower(),
                    full_name=settings.admin_name,
                    password_hash=hash_password(settings.admin_password),
                    role="superadmin",
                )
            )

        existing = await db.scalar(select(func.count()).select_from(Category))
        if not existing:
            cats: dict[str, Category] = {}
            for name, name_km, slug, icon, order in CATEGORIES:
                c = Category(
                    name=name, name_km=name_km, slug=slug, icon=icon, sort_order=order,
                    description=f"{name} collection",
                )
                db.add(c)
                cats[slug] = c
            await db.flush()

            for p in PRODUCTS:
                product = Product(
                    category_id=cats[p["category"]].id,
                    name=p["name"], name_km=p["name_km"],
                    slug=p["sku"].lower(), sku=p["sku"],
                    description=p["desc"], description_km=p["desc_km"],
                    price=Decimal(p["price"]),
                    discount_price=Decimal(p["discount"]) if p["discount"] else None,
                    stock_quantity=p["stock"], product_type=p["type"],
                    is_featured=p["featured"], digital_file_url=p.get("digital_file_url"),
                    status="active",
                )
                db.add(product)
                await db.flush()
                db.add(ProductImage(product_id=product.id, url=p["image"], sort_order=0))

        coupon_count = await db.scalar(select(func.count()).select_from(Coupon))
        if not coupon_count:
            db.add(
                Coupon(
                    code="WELCOME10", description="10% off your first order",
                    coupon_type="percent", value=Decimal("10"),
                    min_subtotal=Decimal("10"), max_discount=Decimal("20"),
                    usage_limit=1000, per_user_limit=1, is_active=True,
                )
            )
            db.add(
                Coupon(
                    code="KHQR5", description="$5 off orders over $40",
                    coupon_type="fixed", value=Decimal("5"),
                    min_subtotal=Decimal("40"), usage_limit=500,
                    per_user_limit=2, is_active=True,
                )
            )

        for key, value, group, secret in DEFAULT_SETTINGS:
            if not await db.scalar(select(Setting).where(Setting.key == key)):
                db.add(Setting(key=key, value=value, group=group, is_secret=secret))

        await db.commit()
    print("Seed complete. Admin:", settings.admin_email)


if __name__ == "__main__":
    import sys

    asyncio.run(seed(reset="--reset" in sys.argv))
