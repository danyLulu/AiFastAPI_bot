from celery import Celery
from celery.schedules import crontab
from sqlalchemy import func, select

from app.ai.generator import generate_post
from app.config import get_settings
from app.models import Keyword, NewsItem, Post, PostStatus, PublishedMessage, Source, SourceType
from app.news_parser.sites import parse_site_source
from app.news_parser.telegram import parse_tg_source
from app.telegram.publisher import publish_message_sync
from app.utils import db_session, detect_language_is_supported, init_db, log_error, logger

settings = get_settings()

celery_app = Celery("aibot", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.timezone = "UTC"
celery_app.conf.beat_schedule = {
    "collect-news-every-30m": {
        "task": "app.tasks.collect_news_task",
        "schedule": crontab(minute=f"*/{settings.parse_interval_minutes}"),
    }
}


def _save_news(items: list[NewsItem]) -> int:
    inserted = 0
    with db_session() as session:
        for item in items:
            exists = session.scalar(select(NewsItem.id).where(NewsItem.dedupe_hash == item.dedupe_hash))
            if exists:
                continue
            session.add(item)
            inserted += 1
    return inserted


def _matches_keywords(text: str, keywords: list[str]) -> bool:
    if not keywords:
        return True
    text_l = text.lower()
    return any(word in text_l for word in keywords)


@celery_app.task(name="app.tasks.collect_news_task")
def collect_news_task() -> dict:
    init_db()
    collected = 0

    with db_session() as session:
        sources = list(session.scalars(select(Source).where(Source.enabled.is_(True))))

    for source in sources:
        try:
            if source.type == SourceType.site:
                items = parse_site_source(source)
            else:
                items = parse_tg_source(source)
            collected += _save_news(items)
        except Exception as exc:
            log_error("collect", f"Source failed: {source.name}", str(exc))

    workflow_result = filter_and_generate_task.delay()
    return {"collected": collected, "next_task_id": workflow_result.id}


@celery_app.task(name="app.tasks.filter_and_generate_task")
def filter_and_generate_task() -> dict:
    init_db()
    generated = 0

    with db_session() as session:
        keywords = [k.word.lower() for k in session.scalars(select(Keyword))]
        posts_count_subq = select(func.count(Post.id)).where(Post.news_id == NewsItem.id).scalar_subquery()
        candidates = list(session.scalars(select(NewsItem).where(posts_count_subq == 0).order_by(NewsItem.published_at.desc())))

        for news in candidates:
            text = f"{news.title} {news.summary} {news.raw_text or ''}"
            if not detect_language_is_supported(text):
                continue
            if not _matches_keywords(text, keywords):
                continue

            post = Post(news_id=news.id, status=PostStatus.new)
            session.add(post)
            session.flush()

            try:
                generated_text = generate_post(news)
                post.generated_text = generated_text
                post.status = PostStatus.generated
                generated += 1
            except Exception as exc:
                post.status = PostStatus.failed
                post.error = str(exc)
                log_error("generate", f"Generation failed for news={news.id}", str(exc))

    publish_generated_posts_task.delay()
    return {"generated": generated}


@celery_app.task(name="app.tasks.publish_generated_posts_task")
def publish_generated_posts_task() -> dict:
    init_db()
    published = 0

    with db_session() as session:
        posts = list(session.scalars(select(Post).where(Post.status == PostStatus.generated).order_by(Post.created_at.asc())))

        for post in posts:
            already = session.scalar(select(PublishedMessage.id).where(PublishedMessage.post_id == post.id))
            if already:
                continue
            try:
                msg_id = publish_message_sync(post.generated_text)
                post.status = PostStatus.published
                session.add(PublishedMessage(post_id=post.id, telegram_message_id=msg_id))
                published += 1
            except Exception as exc:
                post.status = PostStatus.failed
                post.error = str(exc)
                log_error("publish", f"Publish failed for post={post.id}", str(exc))

    logger.info("Published posts: %s", published)
    return {"published": published}
