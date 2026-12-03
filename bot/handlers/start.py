from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from backend.models import User
from backend.services import catalog, settings_service
from bot.handlers.common import answer, replace
from bot.keyboards.menus import language_kb, main_menu
from bot.services.i18n import LANG_NAMES, t
from bot.services.ui import esc, order_amount, usd

router = Router(name="start")


async def home_text(session, lang: str, user: User) -> str:
    store = await settings_service.get_setting(session, "store_name", "SmartShop")
    text = t(lang, "welcome", store=esc(store))
    featured = await catalog.featured_products(session, limit=3)
    if featured:
        lines = [f"\n\n{t(lang, 'home.featured')}"]
        for p in featured:
            lines.append(f"• {esc(p.name_km if lang == 'km' and p.name_km else p.name)} — {usd(p.effective_price)}")
        text += "\n".join(lines)
    return text


async def send_home(message: Message, session, user: User, lang: str) -> None:
    await message.answer(
        await home_text(session, lang, user), reply_markup=main_menu(lang),
        disable_web_page_preview=True,
    )


@router.message(CommandStart(deep_link=True))
async def start_deep_link(message: Message, session, user: User, lang: str, command: CommandStart):
    payload = (command.args or "").strip()
    if payload.startswith("order_"):
        from backend.services import orders as order_service
        from bot.handlers.orders import show_order

        try:
            order = await order_service.get_order(session, int(payload.split("_", 1)[1]), user.id)
        except (ValueError, IndexError):
            order = None
        if order:
            await show_order(message, session, user, lang, order)
            return
    await send_home(message, session, user, lang)


@router.message(CommandStart())
async def start(message: Message, session, user: User, lang: str, state: FSMContext):
    await state.clear()
    await send_home(message, session, user, lang)


@router.message(Command("menu"))
async def menu_command(message: Message, session, user: User, lang: str, state: FSMContext):
    await state.clear()
    await send_home(message, session, user, lang)


@router.message(Command("help"))
async def help_command(message: Message, session, user: User, lang: str):
    support = await settings_service.get_setting(session, "support_telegram", "@support")
    await message.answer(
        t(lang, "contact.text",
          telegram=support, phone=await settings_service.get_setting(session, "store_phone", ""),
          email=await settings_service.get_setting(session, "store_email", ""),
          address=await settings_service.get_setting(session, "store_address", "")),
        reply_markup=main_menu(lang),
    )


@router.message(Command("cancel"))
async def cancel_command(message: Message, session, user: User, lang: str, state: FSMContext):
    await state.clear()
    await message.answer(t(lang, "action.cancelled"))
    await send_home(message, session, user, lang)


@router.callback_query(F.data == "m:home")
async def home_callback(callback: CallbackQuery, session, user: User, lang: str, state: FSMContext):
    await state.clear()
    await answer(callback)
    await replace(callback, await home_text(session, lang, user), main_menu(lang))


@router.callback_query(F.data == "m:lang")
async def language_menu(callback: CallbackQuery, lang: str):
    await answer(callback)
    await replace(callback, t(lang, "language.title"), language_kb(lang))


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, session, user: User, state: FSMContext):
    new_lang = callback.data.split(":", 1)[1]
    if new_lang not in LANG_NAMES:
        await answer(callback, "Unsupported language", alert=False)
        return
    user.language = new_lang
    await state.clear()
    await session.flush()
    await answer(callback, t(new_lang, "language.saved"))
    await replace(callback, await home_text(session, new_lang, user), main_menu(new_lang))


@router.callback_query(F.data == "m:contact")
async def contact(callback: CallbackQuery, session, lang: str):
    support = await settings_service.get_setting(session, "support_telegram", "@support")
    text = t(
        lang, "contact.text",
        telegram=esc(support),
        phone=esc(await settings_service.get_setting(session, "store_phone", "—")),
        email=esc(await settings_service.get_setting(session, "store_email", "—")),
        address=esc(await settings_service.get_setting(session, "store_address", "—")),
    )
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton

    kb = InlineKeyboardBuilder()
    if support:
        url = f"https://t.me/{support.lstrip('@')}" if support.startswith("@") else support
        kb.row(InlineKeyboardButton(text=t(lang, "menu.contact"), url=url))
    kb.row(InlineKeyboardButton(text=t(lang, "btn.main_menu"), callback_data="m:home"))
    await answer(callback)
    await replace(callback, text, kb.as_markup())


@router.callback_query(F.data == "m:acct")
async def account(callback: CallbackQuery, session, user: User, lang: str):
    text = t(
        lang, "account.text",
        name=esc(user.first_name),
        telegram_id=user.telegram_id,
        phone=esc(user.phone or t(lang, "account.no_phone")),
        language=LANG_NAMES.get(lang, lang),
        orders=user.total_orders,
        spent=f"{float(user.total_spent):,.2f}",
    )
    await answer(callback)
    await replace(callback, text, main_menu(lang))
