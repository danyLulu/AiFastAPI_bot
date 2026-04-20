from app.ai.openai_client import OpenAIClient
from app.models import NewsItem

PROMPT_TEMPLATE = """
Ты редактор Telegram-канала о новостях.

Сделай краткий, яркий и интересный пост на русском языке.
Требования:
- длина 3-6 предложений;
- добавь 1-3 emoji;
- добавь call to action в конце;
- избегай кликбейта и недостоверных утверждений.

Новость:
Заголовок: {title}
Источник: {source}
Дата: {published_at}
Ссылка: {url}
Кратко: {summary}
Сырой текст: {raw_text}
""".strip()


def generate_post(news: NewsItem) -> str:
    client = OpenAIClient()
    prompt = PROMPT_TEMPLATE.format(
        title=news.title,
        source=news.source,
        published_at=news.published_at.isoformat(),
        url=news.url or "нет",
        summary=news.summary,
        raw_text=news.raw_text or "",
    )
    return client.generate_text(prompt)
