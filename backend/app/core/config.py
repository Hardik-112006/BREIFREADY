"""Application settings loaded from environment variables."""

from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized configuration for BriefReady backend."""

    APP_NAME: str = "BriefReady"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str = "sqlite:///./briefready_dev.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
    FRONTEND_URL: str = ""
    VERCEL_PROJECT_PRODUCTION_URL: str = ""  # set by Vercel, without https://
    RESEND_API_KEY: str = ""
    RESET_TOKEN_EXPIRE_MINUTES: int = 30

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    # Used when GEMINI_MODEL is overloaded or unavailable. Empty turns it off.
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: int = 60

    # Used for advisory estimates only. The rate is in the same currency as the client's budget.
    DEFAULT_HOURLY_RATE: float = 1000.0
    WEEKLY_HOURS: float = 30.0

    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def public_site_url(self) -> str:
        """Address used in emailed links: the configured one, else the live site, else local."""
        if self.FRONTEND_URL:
            return self.FRONTEND_URL.rstrip("/")
        if self.VERCEL_PROJECT_PRODUCTION_URL:
            return f"https://{self.VERCEL_PROJECT_PRODUCTION_URL}"
        return "http://localhost:5174"

    @field_validator("DATABASE_URL")
    @classmethod
    def select_postgres_driver(cls, value: str) -> str:
        """Name the installed driver, because SQLAlchemy's default differs between versions.

        Hosting providers hand out plain postgres:// or postgresql:// URLs.
        """
        scheme, separator, rest = value.partition("://")
        if separator and scheme in ("postgres", "postgresql"):
            driver = "psycopg2" if find_spec("psycopg2") else "psycopg"
            return f"postgresql+{driver}://{rest}"
        return value

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
        return value


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
