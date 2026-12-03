from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.menus import main_menu
from bot.services.i18n import t

router = Router(name="fallback")


@router.message()
async def unknown_message(message: Message, session, user, lang: str, state: FSMContext):
    if await state.get_state():
        await message.answer(
            "↩️ " + t(lang, "action.cancelled") + "\n" + t(lang, "menu.title"),
            reply_markup=main_menu(lang),
        )
        await state.clear()
        return
    await message.answer(t(lang, "menu.title"), reply_markup=main_menu(lang))


@router.callback_query()
async def unknown_callback(callback: CallbackQuery, lang: str):
    await callback.answer(t(lang, "error.generic"), show_alert=False)
