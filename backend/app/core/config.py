"""Typed configuration for the application."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Values may be overridden by TIP_-prefixed environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="TIP_", env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Travel Itinerary Planner"
    app_version: str = "0.1.0"
    env: Literal["development", "test", "production"] = "development"
    jwt_secret: SecretStr | None = None
    refresh_cookie_secure: bool = True
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'backend' / 'itinerary.sqlite3').as_posix()}"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process."""
    return Settings()