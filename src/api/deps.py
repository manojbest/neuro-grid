from functools import lru_cache

from config import Settings, get_settings
from services.generate_service import GenerateService


@lru_cache
def get_generate_service() -> GenerateService:
    return GenerateService()


def get_app_settings() -> Settings:
    return get_settings()
