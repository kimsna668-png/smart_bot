from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User as TgUser

from backend.core.rate_limit import hit
from backend.db import SessionLocal
from backend.services import notifications
from backend.services.customers import get_or_create_user

logger = logging.getLogger(__name__)


class BotContextMiddleware(BaseMiddleware):
    """One DB session per update + customer provisioning + soft rate limit."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if not tg_user:
            return await handler(event, data)

        if not await hit(f"tg:{tg_user.id}", limit=30, window_seconds=10):
            if isinstance(event, CallbackQuery):
                await event.answer("⏳ Too many requests. Please slow down.", show_alert=False)
            elif isinstance(event, Message):
                await event.answer("⏳ Too many requests. Please slow down.")
            return None

        async with SessionLocal() as session:
            data["session"] = session
            user, created = await get_or_create_user(
                session,
                tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name or "Customer",
                last_name=tg_user.last_name,
            )
            data["user"] = user
            data["lang"] = user.language if user.language in {"en", "km"} else "en"
            if created:
                await session.commit()
                await notifications.alert_admins(
                    "new_customer_admin",
                    notifications.build_message(
                        "new_customer_admin", "en",
                        extra={"name": user.first_name, "username": user.username},
                    ),
                )
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                logger.exception("Bot handler failed for user %s", tg_user.id)
                raise
