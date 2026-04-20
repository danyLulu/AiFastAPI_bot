from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import PostStatus, SourceType


class SourceCreate(BaseModel):
    type: SourceType
    name: str = Field(min_length=2, max_length=255)
    url: str
    enabled: bool = True


class SourceUpdate(BaseModel):
    type: SourceType | None = None
    name: str | None = None
    url: str | None = None
    enabled: bool | None = None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: SourceType
    name: str
    url: str
    enabled: bool


class KeywordCreate(BaseModel):
    word: str = Field(min_length=2, max_length=100)


class KeywordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    word: str


class NewsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    url: str | None
    summary: str
    source: str
    published_at: datetime


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    news_id: str
    generated_text: str
    published_at: datetime | None
    status: PostStatus
    error: str | None


class GenerateRequest(BaseModel):
    text: str
    title: str = "Ручной пост"
    source: str = "manual"


class GenerateResponse(BaseModel):
    generated_text: str


class PublishRequest(BaseModel):
    text: str
    channel: str | None = None


class PublishResponse(BaseModel):
    telegram_message_id: int


class ErrorLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    stage: str
    message: str
    details: str | None
    created_at: datetime
