from telethon import TelegramClient

from app.config import get_settings

settings = get_settings()


def build_client() -> TelegramClient:
    if not settings.telegram_api_id or not settings.telegram_api_hash:
        raise RuntimeError("Telegram credentials are not configured")
    return TelegramClient(settings.telegram_session, settings.telegram_api_id, settings.telegram_api_hash)
