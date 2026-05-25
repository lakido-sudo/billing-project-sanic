import re
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SANIC_NAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "billing-api"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "postgresql+asyncpg://billing:billing@localhost:5432/billing"

    jwt_secret_key: str = "change-jwt-secret-key-min-32-chars!!"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    payment_secret_key: str = "gfdmhghif38yrf9ew0jkf32"

    @field_validator("app_name")
    @classmethod
    def normalize_sanic_app_name(cls, value: str) -> str:
        normalized = re.sub(r"[^a-zA-Z0-9_-]", "-", value).strip("-")
        if not normalized or not _SANIC_NAME_RE.match(normalized):
            return "billing-api"
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()
