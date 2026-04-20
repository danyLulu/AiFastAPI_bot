from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, desc, select
from sqlalchemy.orm import Session

from app.ai.generator import generate_post
from app.api.schemas import (
    ErrorLogOut,
    GenerateRequest,
    GenerateResponse,
    KeywordCreate,
    KeywordOut,
    NewsOut,
    PostOut,
    PublishRequest,
    PublishResponse,
    SourceCreate,
    SourceOut,
    SourceUpdate,
)
from app.models import ErrorLog, Keyword, NewsItem, Post, PostStatus, Source
from app.tasks import collect_news_task, filter_and_generate_task, publish_generated_posts_task
from app.telegram.publisher import publish_message_sync
from app.utils import SessionLocal, init_db, make_dedupe_hash

router = APIRouter(prefix="/api", tags=["api"])


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.on_event("startup")
def on_startup() -> None:
    init_db()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/sources/", response_model=SourceOut, status_code=status.HTTP_201_CREATED)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)) -> Source:
    src = Source(**payload.model_dump())
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.get("/sources/", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)) -> list[Source]:
    return list(db.scalars(select(Source).order_by(Source.id.asc())))


@router.put("/sources/{source_id}", response_model=SourceOut)
def update_source(source_id: int, payload: SourceUpdate, db: Session = Depends(get_db)) -> Source:
    src = db.get(Source, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(src, key, value)
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(source_id: int, db: Session = Depends(get_db)) -> None:
    src = db.get(Source, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(src)
    db.commit()


@router.post("/keywords/", response_model=KeywordOut, status_code=status.HTTP_201_CREATED)
def create_keyword(payload: KeywordCreate, db: Session = Depends(get_db)) -> Keyword:
    keyword = Keyword(word=payload.word.strip().lower())
    db.add(keyword)
    db.commit()
    db.refresh(keyword)
    return keyword


@router.get("/keywords/", response_model=list[KeywordOut])
def list_keywords(db: Session = Depends(get_db)) -> list[Keyword]:
    return list(db.scalars(select(Keyword).order_by(Keyword.word.asc())))


@router.delete("/keywords/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_keyword(keyword_id: int, db: Session = Depends(get_db)) -> None:
    deleted = db.execute(delete(Keyword).where(Keyword.id == keyword_id))
    if deleted.rowcount == 0:
        raise HTTPException(status_code=404, detail="Keyword not found")
    db.commit()


@router.get("/news/", response_model=list[NewsOut])
def list_news(limit: int = 100, db: Session = Depends(get_db)) -> list[NewsItem]:
    return list(db.scalars(select(NewsItem).order_by(desc(NewsItem.published_at)).limit(limit)))


@router.get("/posts/", response_model=list[PostOut])
def list_posts(limit: int = 100, db: Session = Depends(get_db)) -> list[Post]:
    return list(db.scalars(select(Post).order_by(desc(Post.created_at)).limit(limit)))


@router.get("/errors/", response_model=list[ErrorLogOut])
def list_errors(limit: int = 100, db: Session = Depends(get_db)) -> list[ErrorLog]:
    return list(db.scalars(select(ErrorLog).order_by(desc(ErrorLog.created_at)).limit(limit)))


@router.post("/generate/", response_model=GenerateResponse)
def generate_manual(payload: GenerateRequest, db: Session = Depends(get_db)) -> GenerateResponse:
    now = datetime.now(timezone.utc)
    dedupe_hash = make_dedupe_hash(payload.title, None, payload.text)
    news = NewsItem(
        title=payload.title,
        url=None,
        summary=payload.text[:500],
        source=payload.source,
        published_at=now,
        raw_text=payload.text,
        dedupe_hash=f"manual:{dedupe_hash}:{now.timestamp()}",
    )
    db.add(news)
    db.flush()

    generated = generate_post(news)
    post = Post(news_id=news.id, generated_text=generated, status=PostStatus.generated)
    db.add(post)
    db.commit()

    return GenerateResponse(generated_text=generated)


@router.post("/publish/", response_model=PublishResponse)
def publish_manual(payload: PublishRequest) -> PublishResponse:
    message_id = publish_message_sync(payload.text, target=payload.channel)
    return PublishResponse(telegram_message_id=message_id)


@router.post("/pipeline/collect")
def run_collect() -> dict:
    task = collect_news_task.delay()
    return {"task_id": task.id, "task": "collect_news_task"}


@router.post("/pipeline/generate")
def run_generate() -> dict:
    task = filter_and_generate_task.delay()
    return {"task_id": task.id, "task": "filter_and_generate_task"}


@router.post("/pipeline/publish")
def run_publish() -> dict:
    task = publish_generated_posts_task.delay()
    return {"task_id": task.id, "task": "publish_generated_posts_task"}
