from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from backend.models import Category, Favorite, Product, User
from backend.services import catalog, cart as cart_service
from bot.handlers.common import answer, replace, replace_with_photo
from bot.keyboards.menus import (
    back_menu, categories_kb, main_menu, product_kb, product_list_kb,
)
from bot.services.i18n import product_name, t
from bot.services.ui import esc, product_caption, usd
from bot.states.checkout import Search

router = Router(name="catalog")


async def _send_list(target, session, lang: str, kind: str, category_id: int | None, page: int, *, edit: bool):
    cat = None
    if kind == "c" and category_id:
        cat = await session.get(Category, category_id)
    result = await catalog.list_products(
        session, category_id=category_id if kind == "c" else None,
        page=page, per_page=6, sort="newest",
    )
    if not result.items:
        text = t(lang, "category.empty") if kind == "c" else t(lang, "shop.empty")
        kb = back_menu(lang, "m:cats" if kind == "c" else "m:home")
        if edit:
            await replace(target, text, kb)
        else:
            await target.answer(text, reply_markup=kb)
        return

    if kind == "c" and cat:
        title = f"📂 <b>{esc(cat.name_km if lang == 'km' and cat.name_km else cat.name)}</b>"
    else:
        title = t(lang, "shop.title")
    text = f"{title}\n{t(lang, 'shop.page', page=result.page, pages=result.pages)}\n\n"
    text += "\n".join(
        f"• {esc(product_name(p, lang))} — <b>{usd(p.effective_price)}</b>" for p in result.items
    )
    text += f"\n\n<i>{t(lang, 'cart.saved_note')}</i>"
    back = f"cat:{cat.id}" if cat else "m:shop"
    kb = product_list_kb(result.items, result.page, result.pages, back, lang)
    if edit:
        await replace(target, text, kb)
    else:
        await target.answer(text, reply_markup=kb, disable_web_page_preview=True)


@router.callback_query(F.data == "m:shop")
async def shop(callback: CallbackQuery, session, lang: str):
    await answer(callback)
    await _send_list(callback, session, lang, "s", None, 1, edit=True)


@router.callback_query(F.data.startswith("pg:"))
async def page_nav(callback: CallbackQuery, session, lang: str):
    try:
        back, page = callback.data[3:].rsplit(":", 1)
        page = max(1, int(page))
        if back.startswith("cat:"):
            kind, category_id = "c", int(back.split(":")[1])
        else:
            kind, category_id = "s", None
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    await answer(callback)
    await _send_list(callback, session, lang, kind, category_id, page, edit=True)


@router.callback_query(F.data == "m:cats")
async def categories(callback: CallbackQuery, session, lang: str):
    cats = await catalog.list_categories(session)
    text = t(lang, "categories.title") if cats else t(lang, "categories.empty")
    await answer(callback)
    await replace(callback, text, categories_kb(cats, lang))


@router.callback_query(F.data.startswith("cat:"))
async def category_products(callback: CallbackQuery, session, lang: str):
    try:
        _, cat_id, page = callback.data.split(":")
        cat_id, page = int(cat_id), int(page)
    except ValueError:
        await answer(callback, t(lang, "error.generic"))
        return
    await answer(callback)
    await _send_list(callback, session, lang, "c", cat_id, page, edit=True)


async def _is_favorite(session, user: User, product_id: int) -> bool:
    return bool(
        await session.scalar(
            select(Favorite.id).where(
                Favorite.user_id == user.id, Favorite.product_id == product_id
            )
        )
    )


async def _show_product(callback: CallbackQuery, session, user: User, lang: str, product_id: int, back: str):
    product = await catalog.get_product(session, product_id)
    if not product:
        await replace(callback, t(lang, "shop.empty"), back_menu(lang))
        return
    product.view_count += 1
    is_fav = await _is_favorite(session, user, product_id)
    in_stock = product.product_type == "digital" or product.stock_quantity > 0
    kb = product_kb(product, lang, back or "m:shop", is_fav, in_stock)
    caption = product_caption(product, lang)
    photo = product.images[0].url if product.images else None
    if photo:
        await replace_with_photo(callback, photo, caption, kb)
    else:
        await replace(callback, caption, kb)


@router.callback_query(F.data.startswith("pr:"))
async def product_detail(callback: CallbackQuery, session, user: User, lang: str):
    try:
        _, pid, back = callback.data.split(":", 2)
        pid = int(pid)
    except ValueError:
        await answer(callback, t(lang, "error.generic"))
        return
    await answer(callback)
    await _show_product(callback, session, user, lang, pid, back)


@router.callback_query(F.data.startswith("add:"))
async def add_to_cart(callback: CallbackQuery, session, user: User, lang: str):
    try:
        _, pid, _back = callback.data.split(":", 2)
        product = await catalog.get_product(session, int(pid))
    except (ValueError, AttributeError):
        product = None
    if not product:
        await answer(callback, t(lang, "error.generic"), alert=True)
        return
    _item, error = await cart_service.add_item(session, user, product, 1)
    if error:
        await answer(callback, t(lang, "error.stock", error=error), alert=True)
        return
    await answer(callback, "✅ " + t(lang, "menu.cart"))


@router.callback_query(F.data.startswith("buy:"))
async def buy_now(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    try:
        pid = int(callback.data.split(":")[1])
        product = await catalog.get_product(session, pid)
    except (ValueError, IndexError):
        product = None
    if not product:
        await answer(callback, t(lang, "error.generic"), alert=True)
        return
    _item, error = await cart_service.add_item(session, user, product, 1)
    if error:
        await answer(callback, t(lang, "error.stock", error=error), alert=True)
        return
    await answer(callback)
    from bot.handlers.checkout import begin_checkout

    await begin_checkout(callback, session, user, lang, state)


@router.callback_query(F.data.startswith("fav:"))
async def toggle_favorite(callback: CallbackQuery, session, user: User, lang: str):
    try:
        _, pid, back = callback.data.split(":", 2)
        pid = int(pid)
    except ValueError:
        await answer(callback, t(lang, "error.generic"))
        return
    favorite = await session.scalar(
        select(Favorite).where(Favorite.user_id == user.id, Favorite.product_id == pid)
    )
    if favorite:
        await session.delete(favorite)
        await answer(callback, t(lang, "favorites.removed"))
    else:
        await session.add(Favorite(user_id=user.id, product_id=pid))
        await answer(callback, t(lang, "favorites.added"))
    await session.flush()
    await _show_product(callback, session, user, lang, pid, back)


@router.callback_query(F.data == "m:favs")
async def favorites(callback: CallbackQuery, session, user: User, lang: str):
    rows = (
        await session.scalars(
            select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
        )
    ).unique().all()
    await answer(callback)
    if not rows:
        await replace(callback, t(lang, "favorites.empty"), main_menu(lang))
        return
    products = [f.product for f in rows if f.product]
    products = [p for p in products if p.status == "active"]
    if not products:
        await replace(callback, t(lang, "favorites.empty"), main_menu(lang))
        return
    text = t(lang, "favorites.title") + "\n\n" + "\n".join(
        f"• {esc(product_name(p, lang))} — <b>{usd(p.effective_price)}</b>" for p in products
    )
    kb = product_list_kb(products, 1, 1, "m:favs", lang)
    await replace(callback, text, kb)


@router.callback_query(F.data == "m:promos")
async def promotions(callback: CallbackQuery, session, lang: str):
    from backend.services import coupons as coupon_service

    rows = await coupon_service.active_promotions(session)
    await answer(callback)
    if not rows:
        await replace(callback, t(lang, "promos.empty"), main_menu(lang))
        return
    lines = [t(lang, "promos.title"), ""]
    for c in rows:
        expires = c.expires_at.strftime("%d %b %Y") if c.expires_at else "∞"
        lines.append(
            t(lang, "promo.line",
              code=esc(c.code), description=esc(c.description or c.coupon_type),
              min=f"{float(c.min_subtotal):,.2f}", expires=expires)
        )
        lines.append("")
    lines.append(f"<i>{t(lang, 'cart.saved_note')}</i>")
    await replace(callback, "\n".join(lines), main_menu(lang))


@router.callback_query(F.data == "m:search")
async def search_start(callback: CallbackQuery, lang: str, state: FSMContext):
    await state.set_state(Search.query)
    await answer(callback)
    await replace(callback, t(lang, "search.prompt"), back_menu(lang))


@router.message(Search.query, F.text)
async def search_run(message: Message, session, lang: str, state: FSMContext):
    query = (message.text or "").strip()
    if len(query) < 2:
        await message.answer(t(lang, "search.prompt"))
        return
    await state.clear()
    result = await catalog.list_products(session, search=query, page=1, per_page=8)
    if not result.items:
        await message.answer(t(lang, "search.empty", query=esc(query)), reply_markup=main_menu(lang))
        return
    text = t(lang, "search.results", query=esc(query), total=result.total) + "\n\n"
    text += "\n".join(
        f"• {esc(product_name(p, lang))} — <b>{usd(p.effective_price)}</b>" for p in result.items
    )
    await message.answer(
        text, reply_markup=product_list_kb(result.items, 1, result.pages, "m:shop", lang),
        disable_web_page_preview=True,
    )
