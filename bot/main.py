"""Telegram bot bootstrap, polling and notification bridge."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from backend.core.config import settings
from backend.db import init_db
from backend.services import notifications
from bot.handlers import cart, catalog, checkout, fallback, orders, start
from bot.keyboards.menus import notification_kb
from bot.middlewares.context import BotContextMiddleware

logger = logging.getLogger(__name__)


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(BotContextMiddleware())
    dp.callback_query.middleware(BotContextMiddleware())
    # Specific flows first; global fallback absolutely last.
    dp.include_router(start.router)
    dp.include_router(catalog.router)
    dp.include_router(cart.router)
    dp.include_router(checkout.router)
    dp.include_router(orders.router)
    dp.include_router(fallback.router)
    return dp


def build_bot() -> Bot:
    if not settings.bot_token or ":" not in settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not configured")
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def make_sender(bot: Bot):
    async def sender(chat_id: int, text: str, event: str, order_id: int | None) -> bool:
        try:
            is_admin = chat_id in settings.admin_ids
            kb = None if is_admin else notification_kb(order_id)
            await bot.send_message(chat_id, text, reply_markup=kb)
            return True
        except Exception:
            logger.exception("Failed to send Telegram notification to %s", chat_id)
            return False

    return sender


async def _set_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="🏠 Main menu"),
            BotCommand(command="menu", description="🏠 Open main menu"),
            BotCommand(command="help", description="📞 Contact & support"),
            BotCommand(command="cancel", description="✖️ Cancel current action"),
        ]
    )


async def run_polling() -> None:
    await init_db()
    bot = build_bot()
    dp = build_dispatcher()
    notifications.register_sender(make_sender(bot))
    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await _set_commands(bot)
        logger.info("Bot @%s is starting (polling)", settings.bot_username)
        await dp.start_polling(bot, handle_signals=False, close_bot_session=True)
    finally:
        notifications.register_sender(None)


def main() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(run_polling())


if __name__ == "__main__":
    main()
