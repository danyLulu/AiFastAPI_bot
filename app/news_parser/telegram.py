import asyncio
from datetime import timezone

from app.config import get_settings
from app.models import NewsItem, Source
from app.telegram.bot import build_client
from app.utils import make_dedupe_hash

settings = get_settings()


async def _parse_tg_source(source: Source) -> list[NewsItem]:
    client = build_client()
    async with client:
        messages = await client.get_messages(source.url, limit=settings.max_tg_items)

    result: list[NewsItem] = []
    for msg in messages:
        text = (msg.message or "").strip()
        if not text:
            continue
        first_line = text.splitlines()[0][:200]
        title = first_line or f"Post from {source.name}"
        published_at = msg.date.astimezone(timezone.utc) if msg.date else None
        if not published_at:
            continue
        summary = text[:500]
        url = None
        if msg.id:
            username = source.url.strip("@")
            if not username.startswith("https://"):
                url = f"https://t.me/{username}/{msg.id}"

        result.append(
            NewsItem(
                title=title,
                url=url,
                summary=summary,
                source=source.name,
                published_at=published_at,
                raw_text=text,
                dedupe_hash=make_dedupe_hash(title=title, url=url, summary=summary),
            )
        )
    return result


def parse_tg_source(source: Source) -> list[NewsItem]:
    return asyncio.run(_parse_tg_source(source))
