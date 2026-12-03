"""Shared rendering helpers for bot handlers."""
from __future__ import annotations

import logging
from pathlib import Path

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardMarkup, Message

from backend.core.config import settings

logger = logging.getLogger(__name__)
BACK = "m:home"


async def replace(callback: CallbackQuery, text: str, kb: InlineKeyboardMarkup | None = None) -> None:
    """Edit the current message; if it is a photo, delete and send a fresh text."""
    msg = callback.message
    if not msg:
        return
    try:
        await msg.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
        return
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass
    await callback.bot.send_message(
        callback.from_user.id, text, reply_markup=kb, disable_web_page_preview=True
    )


async def replace_with_photo(
    callback: CallbackQuery, photo: str, caption: str, kb: InlineKeyboardMarkup | None = None
) -> None:
    msg = callback.message
    if msg:
        try:
            await msg.delete()
        except TelegramBadRequest:
            pass
    await send_product_photo(callback.bot, callback.from_user.id, photo, caption, kb)


def local_or_url(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith("/uploads/"):
        return f"{settings.public_base_url.rstrip('/')}{url}"
    if url.startswith(("http://", "https://")):
        return url
    return None


def qr_file(payment) -> FSInputFile | str | None:
    if payment.qr_image_url and str(payment.qr_image_url).startswith("/uploads/"):
        path = settings.upload_path / str(payment.qr_image_url).removeprefix("/uploads/")
        if path.exists():
            return FSInputFile(str(path), filename=f"KHQR-{payment.tran_id}.png")
    return local_or_url(payment.qr_image_url)


async def send_product_photo(bot, chat_id: int, photo: str, caption: str, kb) -> Message | None:
    url = local_or_url(photo)
    if url:
        try:
            return await bot.send_photo(chat_id, photo=url, caption=caption, reply_markup=kb)
        except TelegramBadRequest as exc:
            logger.warning("Photo failed (%s), falling back to text", exc)
    return await bot.send_message(chat_id, caption, reply_markup=kb, disable_web_page_preview=True)


async def answer(callback: CallbackQuery, text: str | None = None, alert: bool = False) -> None:
    try:
        await callback.answer(text=text, show_alert=alert)
    except TelegramBadRequest:
        pass
