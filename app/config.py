from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Telegram News Bot"
    app_env: str = "dev"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./aibot.db"
    redis_url: str = "redis://localhost:6379/0"

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = "gpt-4o-mini"

    telegram_api_id: int = 0
    telegram_api_hash: str = ""
    telegram_session: str = "aibot_session"
    telegram_target_channel: str = ""

    parse_interval_minutes: int = 30
    max_site_items: int = 20
    max_tg_items: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
