from __future__ import annotations

import asyncio
import logging
import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from backend.core.config import settings
from backend.core.enums import OrderStatus
from backend.db import SessionLocal
from backend.models import User
from backend.payments.aba_payway import AbaPaywayError
from backend.services import cart as cart_service
from backend.services import notifications
from backend.services import orders as order_service
from backend.services import payments as payment_service
from bot.handlers.common import answer, qr_file, replace
from bot.keyboards.menus import (
    confirm_kb, currency_kb, main_menu, order_kb, payment_kb, phone_request_kb,
    remove_reply_kb, skip_kb,
)
from bot.services.i18n import t
from bot.services.ui import cart_summary, esc, order_amount, order_detail_text, order_summary, usd
from bot.states.checkout import Checkout

logger = logging.getLogger(__name__)
router = Router(name="checkout")
_poll_tasks: set[asyncio.Task] = set()


def _clean_phone(raw: str) -> str:
    return re.sub(r"[^0-9+]", "", raw or "")


def _valid_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    return 8 <= len(digits) <= 15


async def begin_checkout(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    cart = await cart_service.get_cart(session, user)
    totals = await cart_service.calculate_totals(session, cart) if cart else None
    if not totals or not totals.lines:
        await replace(callback, t(lang, "cart.empty"), main_menu(lang))
        return
    await state.clear()
    await state.update_data(
        digital_only=not totals.has_physical,
        currency="USD",
        pref_name=user.first_name,
    )
    await state.set_state(Checkout.name)
    await replace(
        callback,
        t(lang, "checkout.name")
        + f"\n\n<i>{esc(user.first_name)}</i>",
        main_menu(lang),
    )


@router.message(Checkout.name, F.text)
async def checkout_name(message: Message, state: FSMContext, lang: str):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer(t(lang, "checkout.name_short"))
        return
    data = await state.get_data()
    await state.update_data(full_name=name[:160])
    await state.set_state(Checkout.phone)
    await message.answer(t(lang, "checkout.phone"), reply_markup=phone_request_kb(lang))


@router.message(Checkout.phone, F.contact)
async def checkout_phone_contact(message: Message, state: FSMContext, lang: str, user: User):
    phone = message.contact.phone_number if message.contact else ""
    await _save_phone(message, state, lang, phone)


@router.message(Checkout.phone, F.text)
async def checkout_phone_text(message: Message, state: FSMContext, lang: str, user: User):
    await _save_phone(message, state, lang, message.text)


async def _save_phone(message: Message, state: FSMContext, lang: str, raw: str):
    phone = _clean_phone(raw)
    if not _valid_phone(phone):
        await message.answer(t(lang, "checkout.phone_invalid"), reply_markup=phone_request_kb(lang))
        return
    data = await state.get_data()
    await state.update_data(phone=phone)
    if data.get("digital_only"):
        await state.set_state(Checkout.notes)
        await message.answer(t(lang, "checkout.notes"), reply_markup=skip_kb(lang))
    else:
        await state.set_state(Checkout.address)
        await message.answer(t(lang, "checkout.address"), reply_markup=remove_reply_kb())


@router.message(Checkout.address, F.text)
async def checkout_address(message: Message, state: FSMContext, lang: str):
    address = message.text.strip()
    if len(address) < 5:
        await message.answer(t(lang, "checkout.address"))
        return
    await state.update_data(address_line=address[:400])
    await state.set_state(Checkout.province)
    await message.answer(t(lang, "checkout.province"))


@router.message(Checkout.province, F.text)
async def checkout_province(message: Message, state: FSMContext, lang: str):
    province = message.text.strip()
    if len(province) < 2:
        await message.answer(t(lang, "checkout.province"))
        return
    await state.update_data(province=province[:120])
    await state.set_state(Checkout.notes)
    await message.answer(t(lang, "checkout.notes"), reply_markup=skip_kb(lang))


@router.message(Checkout.notes, F.text)
async def checkout_notes(message: Message, state: FSMContext, lang: str):
    text = message.text.strip()
    if text != t(lang, "btn.skip"):
        await state.update_data(notes=text[:1000])
    await state.set_state(Checkout.currency)
    await message.answer(t(lang, "checkout.currency"), reply_markup=currency_kb(lang))


async def _summary(session, user: User, data: dict, lang: str) -> str:
    cart = await cart_service.get_cart(session, user)
    totals = await cart_service.calculate_totals(
        session, cart, currency=data.get("currency", "USD")
    ) if cart else None
    if not totals or not totals.lines:
        return t(lang, "cart.empty")
    lines = [t(lang, "cart.title"), ""]
    for line in totals.lines:
        lines.append(
            f"• {esc(line['product'].name)} × {line['quantity']} — {usd(line['line_total'])}"
        )
    lines += [
        "",
        f"👤 {esc(data.get('full_name', ''))} · {esc(data.get('phone', ''))}",
    ]
    if not data.get("digital_only"):
        lines.append(f"🏠 {esc(data.get('address_line', ''))}, {esc(data.get('province', ''))}")
    if data.get("notes"):
        lines.append(f"📝 {esc(data['notes'])}")
    lines += [
        "",
        f"{t(lang, 'cart.subtotal')}: {usd(totals.subtotal)}",
        f"{t(lang, 'cart.discount')}: −{usd(totals.discount)}",
        f"{t(lang, 'cart.delivery')}: "
        + (t(lang, "cart.delivery_free") if totals.delivery_fee == 0 else usd(totals.delivery_fee)),
    ]
    if totals.currency == "KHR":
        lines.append(
            f"{t(lang, 'cart.total')}: <b>{int(totals.display_total):,} KHR</b> (${float(totals.total):,.2f})"
        )
    else:
        lines.append(f"{t(lang, 'cart.total')}: <b>{usd(totals.total)}</b>")
    return "\n".join(lines)


@router.callback_query(Checkout.currency, F.data.startswith("cur:"))
async def choose_currency(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    currency = callback.data.split(":")[1]
    if currency not in {"USD", "KHR"}:
        await answer(callback, t(lang, "error.generic"))
        return
    await state.update_data(currency=currency)
    await state.set_state(Checkout.confirm)
    data = await state.get_data()
    summary = await _summary(session, user, data, lang)
    await answer(callback)
    await replace(
        callback,
        t(lang, "checkout.confirm", summary=summary),
        confirm_kb(lang),
    )


@router.callback_query(F.data == "co:cancel")
async def cancel_checkout(callback: CallbackQuery, lang: str, state: FSMContext, session, user: User):
    await state.clear()
    await answer(callback, t(lang, "action.cancelled"))
    await replace(callback, t(lang, "menu.title"), main_menu(lang))


@router.callback_query(Checkout.confirm, F.data == "co:confirm")
async def confirm_order(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    data = await state.get_data()
    await answer(callback, t(lang, "checkout.creating"))
    if not data.get("full_name") or not data.get("phone"):
        await state.clear()
        await replace(callback, t(lang, "error.generic"), main_menu(lang))
        return
    checkout = order_service.CheckoutData(
        customer_name=data["full_name"],
        phone=data["phone"],
        address_line=data.get("address_line"),
        province=data.get("province"),
        notes=data.get("notes"),
        payment_method="aba_khqr",
        currency=data.get("currency", "USD"),
    )
    try:
        order = await order_service.create_order(session, user, checkout)
    except order_service.OrderError as exc:
        await state.clear()
        await replace(callback, t(lang, "error.stock", error=esc(exc)), main_menu(lang))
        return
    await state.clear()

    try:
        payment = await payment_service.create_payment(session, order)
        await session.commit()
    except (AbaPaywayError, Exception) as exc:
        await session.commit()
        logger.exception("Payment creation failed for order %s: %s", order.order_number, exc)
        order = await order_service.get_order(session, order.id)
        await callback.message.answer(
            t(lang, "error.generic"),
            reply_markup=order_kb(order, lang) if order else main_menu(lang),
        )
        return

    await notifications.alert_admins(
        "new_order_admin",
        notifications.build_message("new_order_admin", "en", order),
        order=order,
    )
    await _send_qr(callback.bot, callback.from_user.id, order, payment, lang)
    if not settings.aba_enabled and settings.aba_poll_interval:
        # Demo QR can never auto-settle; skip wasteful polling.
        return
    task = asyncio.create_task(
        _poll_payment(callback.bot, order.id, callback.from_user.id, payment.id, lang)
    )
    _poll_tasks.add(task)
    task.add_done_callback(_poll_tasks.discard)


async def _send_qr(bot, chat_id: int, order, payment, lang: str) -> Message | None:
    from bot.services.ui import payment_caption

    caption = payment_caption(order, payment, lang)
    kb = payment_kb(order, payment, lang)
    photo = qr_file(payment)
    try:
        if isinstance(photo, FSInputFile):
            return await bot.send_photo(chat_id, photo, caption=caption, reply_markup=kb)
        if isinstance(photo, str):
            return await bot.send_photo(chat_id, photo=photo, caption=caption, reply_markup=kb)
    except Exception:
        logger.exception("Failed to send QR photo")
    return await bot.send_message(chat_id, caption, reply_markup=kb)


async def _poll_payment(bot, order_id: int, chat_id: int, payment_id: int, lang: str):
    """Background verification loop; the webhook remains the primary path."""
    deadline = asyncio.get_event_loop().time() + settings.aba_qr_lifetime_minutes * 60
    interval = max(5, settings.aba_poll_interval)
    while asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(interval)
        try:
            async with SessionLocal() as db:
                order = await order_service.get_order(db, order_id)
                if not order:
                    return
                if order.status == OrderStatus.PAID or order.status == OrderStatus.CONFIRMED:
                    await db.commit()
                    return
                if order.status not in {OrderStatus.WAITING_FOR_PAYMENT, OrderStatus.PENDING}:
                    await db.commit()
                    return
                result = await payment_service.verify_order(db, order)
                await db.commit()
                if result == "PAID":
                    return
        except Exception:
            logger.exception("Background payment verification failed")


@router.callback_query(F.data.startswith("pay:check:"))
async def check_payment(callback: CallbackQuery, session, user: User, lang: str):
    try:
        order_id = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    order = await order_service.get_order(session, order_id, user.id)
    if not order:
        await answer(callback, t(lang, "error.generic"))
        return
    result = await payment_service.verify_order(session, order)
    await session.commit()
    order = await order_service.get_order(session, order_id, user.id)
    if result == "PAID":
        await answer(callback, t(lang, "payment.paid"), alert=True)
        await callback.message.answer(
            order_detail_text(order, lang), reply_markup=order_kb(order, lang)
        )
    elif result in {"PENDING", "VERIFY_ERROR", "NO_PAYMENT"}:
        await answer(callback, t(lang, "payment.pending"), alert=True)
    else:
        await answer(callback, t(lang, "payment.failed"), alert=True)


@router.callback_query(F.data.startswith("pay:new:"))
async def new_payment(callback: CallbackQuery, session, user: User, lang: str):
    try:
        order_id = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    order = await order_service.get_order(session, order_id, user.id)
    if not order or order.status not in {"pending", "waiting_for_payment", "payment_failed"}:
        await answer(callback, t(lang, "payment.failed"), alert=True)
        return
    try:
        payment = await payment_service.create_payment(session, order, force_new=True)
        await session.commit()
    except Exception as exc:
        logger.exception("Retry payment failed: %s", exc)
        await answer(callback, t(lang, "error.generic"), alert=True)
        return
    await answer(callback)
    await _send_qr(callback.bot, callback.from_user.id, order, payment, lang)
    if settings.aba_enabled and settings.aba_poll_interval:
        task = asyncio.create_task(
            _poll_payment(callback.bot, order.id, callback.from_user.id, payment.id, lang)
        )
        _poll_tasks.add(task)
        task.add_done_callback(_poll_tasks.discard)


@router.callback_query(F.data.startswith("pay:cancel:"))
async def cancel_payment(callback: CallbackQuery, session, user: User, lang: str):
    try:
        order_id = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    order = await order_service.get_order(session, order_id, user.id)
    if order and order.status in {"pending", "waiting_for_payment", "payment_failed"}:
        await order_service.update_status(
            session, order, OrderStatus.CANCELLED, reason="Cancelled by customer", force=True
        )
        await session.commit()
        await answer(callback, t(lang, "action.cancelled"))
        await callback.message.answer(t(lang, "menu.title"), reply_markup=main_menu(lang))
    else:
        await answer(callback, t(lang, "error.generic"))
