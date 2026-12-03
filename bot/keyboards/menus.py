"""Inline and reply keyboards for the customer bot."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.models import Order
from bot.services.i18n import product_name, t
from bot.services.ui import payment_status_label, usd


def _btn(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def main_menu(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn(t(lang, "menu.home"), "m:home"), _btn(t(lang, "menu.shop"), "m:shop"))
    kb.row(_btn(t(lang, "menu.search"), "m:search"), _btn(t(lang, "menu.categories"), "m:cats"))
    kb.row(_btn(t(lang, "menu.cart"), "m:cart"), _btn(t(lang, "menu.orders"), "m:orders"))
    kb.row(_btn(t(lang, "menu.favorites"), "m:favs"), _btn(t(lang, "menu.promotions"), "m:promos"))
    kb.row(_btn(t(lang, "menu.account"), "m:acct"), _btn(t(lang, "menu.language"), "m:lang"))
    kb.row(_btn(t(lang, "menu.contact"), "m:contact"))
    return kb.as_markup()


def back_menu(lang: str, back: str = "m:home") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn(t(lang, "btn.back"), back), _btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def categories_kb(categories, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in categories:
        label = f"{c.icon or '📂'} {c.name_km if lang == 'km' and c.name_km else c.name}"
        kb.row(_btn(label, f"cat:{c.id}:1"))
    kb.row(_btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def product_list_kb(products, page: int, pages: int, back: str, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for p in products:
        label = f"{product_name(p, lang)} · {usd(p.effective_price)}"
        if len(label) > 58:
            label = label[:55] + "…"
        kb.row(_btn(label, f"pr:{p.id}:{back}"))
    nav = []
    if page > 1:
        nav.append(_btn(t(lang, "btn.prev"), f"pg:{back}:{page - 1}"))
    if page < pages:
        nav.append(_btn(t(lang, "btn.next"), f"pg:{back}:{page + 1}"))
    if nav:
        kb.row(*nav)
    kb.row(_btn(t(lang, "btn.back"), back if back.startswith("m:") else f"pg:{back}:1"))
    return kb.as_markup()


def _back_callback(back: str) -> str:
    """Product detail back button must open a list/category page, not a raw category key."""
    if back.startswith("cat:"):
        return f"cat:{back.split(':')[1]}:1"
    return back if back.startswith("m:") else "m:shop"


def product_kb(product, lang: str, back: str, is_favorite: bool, in_stock: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if in_stock:
        kb.row(_btn(t(lang, "btn.add_cart"), f"add:{product.id}:{back}"))
        kb.row(_btn(t(lang, "btn.buy_now"), f"buy:{product.id}"))
    fav_label = t(lang, "btn.unfavorite") if is_favorite else t(lang, "btn.favorite")
    kb.row(
        _btn(fav_label, f"fav:{product.id}:{back}"),
        _btn(t(lang, "btn.back"), _back_callback(back)),
    )
    return kb.as_markup()


def cart_kb(totals, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for line in totals.lines:
        item = line["item"]
        pid = line["product"].id
        kb.row(
            _btn("➖", f"qty:dec:{pid}"),
            _btn(str(line["quantity"]), "noop"),
            _btn("➕", f"qty:inc:{pid}"),
            _btn(t(lang, "btn.remove"), f"rm:{pid}"),
        )
    kb.row(_btn(t(lang, "btn.coupon"), "cart:coupon"), _btn(t(lang, "btn.clear_cart"), "cart:clear"))
    kb.row(_btn(t(lang, "btn.checkout"), "cart:checkout"))
    kb.row(_btn(t(lang, "menu.shop"), "m:shop"), _btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def empty_cart_kb(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn(t(lang, "menu.shop"), "m:shop"))
    kb.row(_btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def currency_kb(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn("🇺🇸 USD ($)", "cur:USD"), _btn("🇰🇭 KHR (៛)", "cur:KHR"))
    kb.row(_btn(t(lang, "btn.cancel"), "co:cancel"))
    return kb.as_markup()


def confirm_kb(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn(t(lang, "btn.confirm"), "co:confirm"))
    kb.row(_btn(t(lang, "btn.cancel"), "co:cancel"))
    return kb.as_markup()


def phone_request_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "btn.share_phone"), request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )


def skip_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "btn.skip"))]],
        resize_keyboard=True, one_time_keyboard=True,
    )


def remove_reply_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def orders_kb(orders: list[Order], page: int, pages: int, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for o in orders:
        kb.row(_btn(
            f"#{o.order_number} · {o.status.replace('_', ' ').title()} · ${float(o.total):,.2f}",
            f"order:{o.id}",
        ))
    nav = []
    if page > 1:
        nav.append(_btn(t(lang, "btn.prev"), f"orders:{page - 1}"))
    if page < pages:
        nav.append(_btn(t(lang, "btn.next"), f"orders:{page + 1}"))
    if nav:
        kb.row(*nav)
    kb.row(_btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def order_kb(order: Order, lang: str, support_url: str | None = None) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if order.status in {"pending", "waiting_for_payment", "payment_failed"}:
        kb.row(_btn(t(lang, "order.pay"), f"pay:new:{order.id}"))
    if support_url:
        kb.row(InlineKeyboardButton(text=t(lang, "order.support"), url=support_url))
    kb.row(_btn(t(lang, "menu.orders"), "m:orders"), _btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def payment_kb(order: Order, payment, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if payment.status == "pending":
        kb.row(_btn(t(lang, "payment.check"), f"pay:check:{order.id}"))
    else:
        kb.row(_btn(t(lang, "btn.retry"), f"pay:new:{order.id}"))
    if payment.checkout_url:
        kb.row(InlineKeyboardButton(text=t(lang, "payment.open"), url=payment.checkout_url))
    kb.row(_btn(t(lang, "btn.view_order"), f"order:{order.id}"), _btn(t(lang, "btn.main_menu"), "m:home"))
    return kb.as_markup()


def language_kb(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(_btn("English 🇬🇧", "lang:en"), _btn("ខ្មែរ 🇰🇭", "lang:km"))
    kb.row(_btn(t(lang, "btn.back"), "m:home"))
    return kb.as_markup()


def notification_kb(order_id: int | None, lang: str = "en") -> InlineKeyboardMarkup | None:
    if not order_id:
        return None
    kb = InlineKeyboardBuilder()
    kb.row(_btn(t(lang, "btn.view_order"), f"order:{order_id}"))
    return kb.as_markup()
