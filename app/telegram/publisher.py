import asyncio

from app.config import get_settings
from app.telegram.bot import build_client

settings = get_settings()


async def publish_message(text: str, target: str | None = None) -> int:
    channel = target or settings.telegram_target_channel
    if not channel:
        raise RuntimeError("telegram_target_channel is empty")

    client = build_client()
    async with client:
        result = await client.send_message(channel, text)
        return int(result.id)


def publish_message_sync(text: str, target: str | None = None) -> int:
    return asyncio.run(publish_message(text, target=target))
