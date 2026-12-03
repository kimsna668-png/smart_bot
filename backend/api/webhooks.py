from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import settings
from backend.core.rate_limit import hit
from backend.db import get_db
from backend.services import payments as payment_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/webhooks", tags=["Webhooks"])


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/aba/payway")
async def aba_payway_callback(request: Request, db: AsyncSession = Depends(get_db)):
    """ABA PayWay server-to-server callback.

    Always returns 200 so ABA does not retry forever on malformed payloads;
    every callback is logged in payment_webhooks and only verified transactions
    settle orders.
    """
    ip = _client_ip(request)
    if not await hit(f"aba-webhook:{ip}", limit=120, window_seconds=60):
        return {"status": "ignored", "reason": "rate limited"}

    content_type = request.headers.get("content-type", "")
    form: dict = {}
    try:
        if "application/json" in content_type:
            form = await request.json()
        else:
            form_data = await request.form()
            form = {k: v for k, v in form_data.items()}
    except Exception:
        return {"status": "ignored", "reason": "invalid payload"}

    if not isinstance(form, dict):
        form = {}
    headers = dict(request.headers)
    try:
        result = await payment_service.process_webhook(db, form, headers, ip=ip)
        await db.commit()
        logger.info("ABA webhook result=%s tran=%s", result.get("result"), form.get("tran_id"))
        return {"status": "ok", **result}
    except Exception:
        await db.rollback()
        logger.exception("ABA webhook processing failed")
        return {"status": "error", "message": "temporarily failed"}


@router.get("/aba/return", response_class=HTMLResponse)
async def aba_return_page(request: Request):
    """Customer-facing page after leaving the ABA checkout."""
    bot_url = f"https://t.me/{settings.bot_username}" if settings.bot_username else settings.public_base_url
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Payment received · {settings.store_name}</title>
<style>
 body{{font-family:system-ui,-apple-system,sans-serif;background:#0f172a;color:#e2e8f0;
      display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}}
 .card{{background:#1e293b;border:1px solid #334155;border-radius:20px;padding:40px 32px;
      max-width:420px;text-align:center;box-shadow:0 20px 60px rgba(0,0,0,.4)}}
 .tick{{width:72px;height:72px;border-radius:50%;background:#0d9488;display:flex;
      align-items:center;justify-content:center;font-size:38px;margin:0 auto 22px}}
 h1{{font-size:22px;margin:0 0 10px}} p{{color:#94a3b8;line-height:1.6;margin:0 0 24px}}
 a{{display:inline-block;background:#14b8a6;color:#042f2e;text-decoration:none;font-weight:700;
      padding:14px 26px;border-radius:12px}}
</style></head>
<body><div class="card"><div class="tick">✓</div>
<h1>Payment submitted</h1>
<p>Your payment is being verified automatically. Return to Telegram to see your order status and receipt.</p>
<a href="{bot_url}">Return to Telegram</a></div></body></html>"""
