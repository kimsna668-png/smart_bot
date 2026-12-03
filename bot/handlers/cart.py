from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from backend.models import User
from backend.services import cart as cart_service
from bot.handlers.common import answer, replace
from bot.keyboards.menus import cart_kb, empty_cart_kb, main_menu
from bot.services.i18n import t
from bot.services.ui import cart_summary
from bot.states.checkout import CouponState

router = Router(name="cart")


async def render_cart(callback: CallbackQuery, session, user: User, lang: str):
    cart = await cart_service.get_cart(session, user)
    totals = await cart_service.calculate_totals(session, cart) if cart else None
    if not totals or not totals.lines:
        await replace(callback, t(lang, "cart.empty"), empty_cart_kb(lang))
        return
    text = cart_summary(totals, lang)
    if totals.coupon_error:
        text += f"\n\n{t(lang, 'coupon.invalid', error=totals.coupon_error)}"
    await replace(callback, text, cart_kb(totals, lang))


@router.callback_query(F.data == "m:cart")
async def show_cart(callback: CallbackQuery, session, user: User, lang: str):
    await answer(callback)
    await render_cart(callback, session, user, lang)


@router.callback_query(F.data.startswith("qty:"))
async def change_qty(callback: CallbackQuery, session, user: User, lang: str):
    try:
        _, action, pid = callback.data.split(":")
        product_id = int(pid)
    except ValueError:
        await answer(callback, t(lang, "error.generic"))
        return
    cart = await cart_service.get_cart(session, user)
    item = await cart_service.get_item(session, cart, product_id) if cart else None
    if not item:
        await answer(callback, t(lang, "error.generic"))
        await render_cart(callback, session, user, lang)
        return
    delta = 1 if action == "inc" else -1
    _item, error = await cart_service.update_quantity(
        session, user, product_id, item.quantity + delta
    )
    if error:
        await answer(callback, t(lang, "error.stock", error=error), alert=True)
    else:
        await answer(callback, t(lang, "cart.updated"))
    await render_cart(callback, session, user, lang)


@router.callback_query(F.data.startswith("rm:"))
async def remove_item(callback: CallbackQuery, session, user: User, lang: str):
    try:
        pid = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await answer(callback, t(lang, "error.generic"))
        return
    await cart_service.remove_item(session, user, pid)
    await answer(callback, t(lang, "cart.removed"))
    await render_cart(callback, session, user, lang)


@router.callback_query(F.data == "cart:clear")
async def clear_cart(callback: CallbackQuery, session, user: User, lang: str):
    cart = await cart_service.get_cart(session, user)
    if cart:
        await cart_service.clear_cart(session, cart)
    await answer(callback, t(lang, "cart.cleared"))
    await render_cart(callback, session, user, lang)


@router.callback_query(F.data == "cart:coupon")
async def coupon_start(callback: CallbackQuery, lang: str, state: FSMContext):
    await state.set_state(CouponState.code)
    await answer(callback)
    await replace(callback, t(lang, "coupon.prompt"), main_menu(lang))


@router.message(CouponState.code, F.text)
async def coupon_apply(message: Message, session, user: User, lang: str, state: FSMContext):
    if message.text.strip() == "/cancel":
        await state.clear()
        await message.answer(t(lang, "action.cancelled"), reply_markup=main_menu(lang))
        return
    _coupon, error = await cart_service.apply_coupon(session, user, message.text.strip())
    await state.clear()
    if error:
        await message.answer(t(lang, "coupon.invalid", error=error), reply_markup=main_menu(lang))
        return
    await message.answer("✅ " + t(lang, "menu.cart"), reply_markup=main_menu(lang))
    cart = await cart_service.get_cart(session, user)
    totals = await cart_service.calculate_totals(session, cart)
    await message.answer(cart_summary(totals, lang), reply_markup=cart_kb(totals, lang))


@router.callback_query(F.data == "cart:checkout")
async def checkout(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    from bot.handlers.checkout import begin_checkout

    await answer(callback)
    await begin_checkout(callback, session, user, lang, state)
