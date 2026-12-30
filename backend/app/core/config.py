"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "FloodWatch AI"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'floodwatch.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    admin_api_key: str = "dev-admin-key-change-me"

    model_artifacts_dir: str = str(PROJECT_ROOT / "models" / "artifacts")
    model_metadata_dir: str = str(PROJECT_ROOT / "models" / "metadata")
    processed_data_dir: str = str(PROJECT_ROOT / "data" / "processed")
    external_data_dir: str = str(PROJECT_ROOT / "data" / "external")
    raw_data_dir: str = str(PROJECT_ROOT / "data" / "raw")

    active_model_name: str = "xgboost"
    active_model_version: str = "1.0.0"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
