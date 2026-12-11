"""Настройки платформы. Значения берутся из переменных окружения или файла .env.

Пример всех параметров лежит в .env.example в корне репозитория.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./ai_interviewer.sqlite3"
    llm_provider: Literal["fake", "gigachat"] = "fake"
    crisis_contacts: str = "+79211823587; +79300041838; +79118495926"


@lru_cache
def get_settings() -> Settings:
    return Settings()
