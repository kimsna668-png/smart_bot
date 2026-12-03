from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from backend.models import Order, User
from backend.services import orders as order_service
from backend.services import settings_service
from bot.handlers.common import answer, replace
from bot.keyboards.menus import back_menu, main_menu, order_kb, orders_kb
from bot.services.i18n import t
from bot.services.ui import order_detail_text

router = Router(name="orders")


async def _support_url(session) -> str | None:
    raw = await settings_service.get_setting(session, "support_telegram", "")
    if not raw:
        return None
    if raw.startswith("@"):
        return f"https://t.me/{raw.lstrip('@')}"
    if raw.startswith("http"):
        return raw
    return None


async def show_order(message: Message, session, user: User, lang: str, order: Order) -> None:
    kb = order_kb(order, lang, await _support_url(session))
    await message.answer(order_detail_text(order, lang), reply_markup=kb)


@router.callback_query(F.data == "m:orders")
async def orders_list(callback: CallbackQuery, session, user: User, lang: str):
    await answer(callback)
    await _render_orders(callback, session, user, lang, 1)


@router.callback_query(F.data.startswith("orders:"))
async def orders_page(callback: CallbackQuery, session, user: User, lang: str):
    try:
        page = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        page = 1
    await answer(callback)
    await _render_orders(callback, session, user, lang, page)


async def _render_orders(callback: CallbackQuery, session, user: User, lang: str, page: int):
    rows, total = await order_service.user_orders(session, user.id, page=page, per_page=5)
    if not rows:
        await replace(callback, t(lang, "orders.empty"), main_menu(lang))
        return
    pages = max(1, (total + 4) // 5)
    await replace(
        callback,
        f"{t(lang, 'orders.title')}\n\n<i>{t(lang, 'shop.page', page=page, pages=pages)}</i>",
        orders_kb(rows, page, pages, lang),
    )


@router.callback_query(F.data.startswith("order:"))
async def order_detail(callback: CallbackQuery, session, user: User, lang: str):
    try:
        order_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    order = await order_service.get_order(session, order_id, user.id)
    if not order:
        await answer(callback, t(lang, "error.generic"), alert=True)
        return
    await answer(callback)
    kb = order_kb(order, lang, await _support_url(session))
    await replace(callback, order_detail_text(order, lang), kb)
