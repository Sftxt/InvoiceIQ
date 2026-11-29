from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_env: str = "development"
    api_prefix: str = "/api"
    database_url: str = ""
    frontend_origins: str = "http://localhost:5173"
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10
    extraction_provider: str = "gemini"
    extraction_api_key: str = ""
    extraction_model: str = "gemini-3.8-flash"
    extraction_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    extraction_timeout_seconds: float = 180.0
    log_level: str = "INFO"
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]

    @property
    def upload_directory(self) -> Path:
        path = Path(self.upload_dir)
        return path if path.is_absolute() else BACKEND_ROOT / path

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()