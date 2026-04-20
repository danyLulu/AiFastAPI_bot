from datetime import datetime, timezone

import feedparser
import requests

from app.config import get_settings
from app.models import NewsItem, Source
from app.utils import make_dedupe_hash

settings = get_settings()


def parse_site_source(source: Source) -> list[NewsItem]:
    items: list[NewsItem] = []

    feed = feedparser.parse(source.url)
    entries = feed.entries[: settings.max_site_items] if getattr(feed, "entries", None) else []

    if not entries:
        response = requests.get(source.url, timeout=15)
        response.raise_for_status()
        text = response.text[:4000]
        title = source.name
        summary = text.replace("\n", " ")[:500]
        item = NewsItem(
            title=title,
            url=source.url,
            summary=summary,
            source=source.name,
            published_at=datetime.now(timezone.utc),
            raw_text=text,
            dedupe_hash=make_dedupe_hash(title=title, url=source.url, summary=summary),
        )
        return [item]

    for entry in entries:
        title = entry.get("title", "Без заголовка").strip()
        url = entry.get("link")
        summary = (entry.get("summary") or "").strip()
        published_struct = entry.get("published_parsed") or entry.get("updated_parsed")
        if published_struct:
            published_at = datetime(*published_struct[:6], tzinfo=timezone.utc)
        else:
            published_at = datetime.now(timezone.utc)

        items.append(
            NewsItem(
                title=title,
                url=url,
                summary=summary,
                source=source.name,
                published_at=published_at,
                raw_text=summary,
                dedupe_hash=make_dedupe_hash(title=title, url=url, summary=summary),
            )
        )

    return items
