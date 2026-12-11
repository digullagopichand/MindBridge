from functools import lru_cache
import os
import secrets
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "MindBridge"
    MINDBRIDGE_ENV: str = "development"
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "") or secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    DATABASE_URL: str = "sqlite:///./mindbridge.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # SMTP Configuration
    SMTP_ENABLED: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@mindbridge.local"
    SMTP_USE_TLS: bool = True

    # Modular AI Configuration
    AI_PROVIDER: str = "local"  # "local", "huggingface", or "llm"
    HUGGINGFACE_MODEL: str = "facebook/bart-large-mnli"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""
    DATA_RETENTION_DAYS: int = 365

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
