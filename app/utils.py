import hashlib
import logging
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base, ErrorLog

settings = get_settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("aibot")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


@contextmanager
def db_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def make_dedupe_hash(title: str, url: str | None, summary: str) -> str:
    base = f"{title.strip().lower()}|{(url or '').strip().lower()}|{summary.strip().lower()}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def log_error(stage: str, message: str, details: str | None = None) -> None:
    logger.error("[%s] %s | %s", stage, message, details or "")
    with db_session() as session:
        session.add(ErrorLog(stage=stage, message=message, details=details))


def detect_language_is_supported(text: str) -> bool:
    if not text:
        return False
    latin = sum(c.isascii() and c.isalpha() for c in text)
    cyr = sum("а" <= c.lower() <= "я" for c in text)
    return (latin + cyr) > 5
