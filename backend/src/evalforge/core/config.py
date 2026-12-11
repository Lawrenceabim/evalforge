from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "EvalForge"
    log_level: str = "info"
    database_url: str
    key_encryption_public_key: str
    key_encryption_private_key: SecretStr | None = None
    # Free hosts have no separate worker process, so the API can run the job loop itself.
    run_worker: bool = False
    # The account behind "Try the demo". Visitors get a read-only session for it.
    # Unset (the default) means the demo button does nothing and /api/auth/demo is a 404.
    demo_email: str | None = None

    @field_validator("database_url")
    @classmethod
    def _asyncpg_url(cls, url: str) -> str:
        return asyncpg_url(url)


def asyncpg_url(url: str) -> str:
    """Accept a plain connection string, e.g. the one Neon gives you, and make it work
    with asyncpg: use the asyncpg driver, turn sslmode=... into ssl=..., and drop the
    libpq-only options asyncpg doesn't understand."""
    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+asyncpg"
    query = []
    for key, value in parse_qsl(parts.query):
        if key == "sslmode":
            query.append(("ssl", value))
        elif key != "channel_binding":
            query.append((key, value))
    return urlunsplit(parts._replace(scheme=scheme, query=urlencode(query)))


@lru_cache
def get_settings() -> Settings:
    return Settings()
