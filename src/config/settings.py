
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[2]

_env_layers_applied = False


def _apply_env_layers() -> None:
    """Merge ``.env`` then ``{ENVIRONMENT}.env`` into ``os.environ`` (once per process).

    Overlay examples: ``local.env``, ``dev.env``, ``prod.env``.
    """
    global _env_layers_applied
    if _env_layers_applied:
        return
    base = _PROJECT_ROOT / ".env"
    if base.is_file():
        load_dotenv(base, override=False)
    env_name = (os.environ.get("ENVIRONMENT") or "local").strip().lower() or "local"
    overlay = _PROJECT_ROOT / f"{env_name}.env"
    if overlay.is_file():
        load_dotenv(overlay, override=True)
    overlay_local = _PROJECT_ROOT / f"{env_name}.env.local"
    if overlay_local.is_file():
        load_dotenv(overlay_local, override=True)
    _env_layers_applied = True


class Settings(BaseSettings):
    """Central settings from environment variables (after layered dotenv merge)."""

    model_config = SettingsConfigDict(
        env_file=None,
        env_nested_delimiter="__",
        extra="ignore",
    )

    app_name: str = "Neuro Grid API"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["local", "dev", "staging", "prod"] = Field(
        default="local",
        validation_alias="ENVIRONMENT",
    )

    api_v1_prefix: str = "/api/v1"
    docs_enabled: bool = True

    chat_model: str = Field(
        default="ollama:llama3.1:8b",
        validation_alias="CHAT_MODEL",
        description="Model id for init_chat_model, e.g. groq:llama-3.1-8b-instant",
    )
    groq_api_key: str | None = Field(
        default=None,
        validation_alias="GROQ_API_KEY",
        description="Groq API key (dev); also read from env by langchain-groq if unset here",
    )

    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False

    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    log_format: Literal["json", "console"] = Field(default="console", validation_alias="LOG_FORMAT")

    cors_origins_raw: str = Field(
        default="*",
        validation_alias="CORS_ORIGINS",
        description="Comma-separated origins, or *",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins(self) -> list[str]:
        raw = self.cors_origins_raw.strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton for the process."""
    _apply_env_layers()
    return Settings()


def clear_settings_cache() -> None:
    """Clear ``get_settings`` cache and allow dotenv layers to apply again (e.g. in tests)."""
    global _env_layers_applied
    _env_layers_applied = False
    get_settings.cache_clear()
