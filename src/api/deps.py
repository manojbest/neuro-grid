from functools import lru_cache

from config import Settings, get_settings
from services.chat_service import ChatService


@lru_cache
def get_chat_service() -> ChatService:
    """Process-wide chat graph (one model binding per worker)."""
    return ChatService.from_settings(get_settings())


def get_app_settings() -> Settings:
    return get_settings()
