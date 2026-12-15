"""Environment-driven application configuration."""

from functools import lru_cache
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel

# Load backend/.env if present without overriding existing system env vars
_BACKEND_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_BACKEND_ROOT / ".env", override=False)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


def _parse_origins(value: str | None) -> List[str]:
    if not value:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL URLs to SQLAlchemy's psycopg2 driver format."""
    cleaned = url.strip()
    if not cleaned:
        return ""
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg2://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg2://" + cleaned[len("postgresql://") :]
    return cleaned


class Settings(BaseModel):
    app_name: str = "WhatIf AI API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    database_url: str = ""
    direct_database_url: str = ""
    db_ssl_mode: str = "require"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle_seconds: int = 300
    max_upload_size_mb: int = 25
    upload_batch_size: int = 1000
    model_artifacts_dir: str = "./artifacts/models"

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.database_url)

    @property
    def migration_database_url(self) -> str:
        """Prefer DIRECT_DATABASE_URL for Alembic DDL; fall back to DATABASE_URL."""
        target = self.direct_database_url.strip() or self.database_url.strip()
        return normalize_database_url(target)

    @property
    def resolved_model_artifacts_dir(self) -> Path:
        raw = Path(self.model_artifacts_dir)
        if raw.is_absolute():
            return raw
        return (_BACKEND_ROOT / raw).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from environment variables."""
    return Settings(
        app_name=os.getenv("APP_NAME", "WhatIf AI API"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        app_env=os.getenv("APP_ENV", "development"),
        debug=_parse_bool(os.getenv("DEBUG"), default=True),
        api_v1_prefix=os.getenv("API_V1_PREFIX", "/api/v1"),
        cors_origins=_parse_origins(os.getenv("CORS_ORIGINS")),
        database_url=os.getenv("DATABASE_URL", ""),
        direct_database_url=os.getenv("DIRECT_DATABASE_URL", ""),
        db_ssl_mode=os.getenv("DB_SSL_MODE", "require"),
        db_pool_size=_parse_int(os.getenv("DB_POOL_SIZE"), default=5),
        db_max_overflow=_parse_int(os.getenv("DB_MAX_OVERFLOW"), default=10),
        db_pool_recycle_seconds=_parse_int(
            os.getenv("DB_POOL_RECYCLE_SECONDS"), default=300
        ),
        max_upload_size_mb=_parse_int(os.getenv("MAX_UPLOAD_SIZE_MB"), default=25),
        upload_batch_size=_parse_int(os.getenv("UPLOAD_BATCH_SIZE"), default=1000),
        model_artifacts_dir=os.getenv("MODEL_ARTIFACTS_DIR", "./artifacts/models"),
    )
