from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "EvalForge"
    log_level: str = "info"
    database_url: str
    # Public half: the API uses it to encrypt provider keys. Safe to share.
    key_encryption_public_key: str
    # Private half: only the worker sets it, so only the worker can decrypt.
    key_encryption_private_key: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
