"""Application settings, loaded from environment variables via pydantic-settings.

Everything the app needs comes from the environment (see .env.example for local dev;
in AWS these are injected as ECS task secrets). No AWS-specific code lives here.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_env: Literal["local", "staging", "prod"] = "local"
    api_prefix: str = "/api/v1"
    timezone: str = "Asia/Seoul"

    # --- Database (PostgreSQL + PostGIS) ---
    database_url: str = "postgresql+asyncpg://artq:artq@localhost:5432/artq"

    # --- Cache / rate limiting (Redis) ---
    redis_url: str = "redis://localhost:6379/0"

    # --- External data sources ---
    kopis_api_key: str = ""
    culture_portal_api_key: str = ""

    # --- AI provider (mock until a real provider is chosen) ---
    ai_provider: str = "mock"
    ai_provider_api_key: str = ""

    # --- Object storage (AI vision uploads only) ---
    aws_region: str = "ap-northeast-2"
    ai_uploads_s3_bucket: str = ""

    # --- Rate limiting ---
    ai_rate_limit_max_requests: int = 20
    ai_rate_limit_window_seconds: int = 600


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton. Use as a FastAPI dependency or import directly."""
    return Settings()


settings = get_settings()
