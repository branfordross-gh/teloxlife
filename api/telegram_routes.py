import os
import logging

from fastapi import APIRouter, Request
from telegram import Update
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

logger = logging.getLogger(__name__)

telegram_router = APIRouter()

@telegram_router.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    from telegram_bot import get_application
    app = get_application()
    if app is None:
        return {"ok": False, "error": "Bot not configured"}
    try:
        data = await request.json()
        if not data or "update_id" not in data:
            return {"ok": False, "error": "Invalid update"}
        update = Update.de_json(data, app.bot)
        await app.process_update(update)
        return {"ok": True}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"ok": False, "error": str(e)}

async def register_webhook():
    from telegram_bot import get_application, TOKEN
    if not TOKEN:
        logger.warning("Telegram bot not configured, skipping webhook registration")
        return
    app = get_application()
    if app is None:
        return
    import httpx
    base_url = os.getenv("SITE_URL", "https://teloxlife.com")
    webhook_url = f"{base_url}/api/telegram/webhook"
    try:
        await app.bot.set_webhook(url=webhook_url)
        info = await app.bot.get_webhook_info()
        logger.info(f"Telegram webhook registered: {info.url}")
    except Exception as e:
        logger.error(f"Failed to register Telegram webhook: {e}")


