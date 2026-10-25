"""Ilova sozlamalari — barcha qiymatlar `.env` yoki muhit o'zgaruvchilaridan olinadi."""

from enum import StrEnum
from functools import cached_property
from pathlib import Path

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

_INSECURE_SECRET = "change-me"  # noqa: S105


class Environment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    # --- Ilova ---
    APP_NAME: str = "FastAPI Boilerplate"
    ENVIRONMENT: Environment = Environment.LOCAL
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["*"]

    # --- Xavfsizlik ---
    SECRET_KEY: SecretStr = SecretStr(_INSECURE_SECRET)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14

    # --- Ma'lumotlar bazasi ---
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: SecretStr = SecretStr("postgres")
    DB_NAME: str = "boilerplate"
    TEST_DATABASE_URL: str = "postgres://postgres:postgres@localhost:5436/boilerplate_test"

    # --- Storage (logs + media) ---
    STORAGE_DIR: Path = BASE_DIR / "storage"
    MEDIA_URL: str = "/media"
    MAX_UPLOAD_SIZE_MB: int = 10

    # --- Logging ---
    LOG_LEVEL: str = "INFO"
    LOG_MAX_BYTES: int = 10 * 1024 * 1024
    LOG_BACKUP_COUNT: int = 5

    # --- Telegram (xatolik alertlari va bildirishnomalar) ---
    TELEGRAM_BOT_TOKEN: SecretStr | None = None
    TELEGRAM_CHAT_ID: str | None = None
    TELEGRAM_LOG_ERRORS: bool = False

    # --- Admin panel (fastadmin) ---
    ADMIN_SITE_NAME: str = "Admin"

    @model_validator(mode="after")
    def _forbid_insecure_secret_in_production(self) -> "Settings":
        secret = self.SECRET_KEY.get_secret_value()
        if self.ENVIRONMENT == Environment.PRODUCTION and (secret == _INSECURE_SECRET or len(secret) < 32):
            raise ValueError(
                "Production muhitida SECRET_KEY kamida 32 belgili tasodifiy qiymat bo'lishi shart"
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION

    @cached_property
    def DATABASE_URL(self) -> str:
        password = self.DB_PASSWORD.get_secret_value()
        return f"postgres://{self.DB_USER}:{password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def LOG_DIR(self) -> Path:
        return self.STORAGE_DIR / "logs"

    @property
    def MEDIA_DIR(self) -> Path:
        return self.STORAGE_DIR / "media"


settings = Settings()
