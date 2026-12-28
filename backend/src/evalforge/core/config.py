from functools import lru_cache
from typing import Literal, Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import SecretStr, field_validator, model_validator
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
    # Where DocuMind runs, e.g. http://localhost:8000. Unset (the default) means DocuMind can't
    # be picked. Only the operator sets it: if users could type an address, they could make
    # this server send requests into its own private network (SSRF).
    documind_url: str | None = None

    @field_validator("database_url")
    @classmethod
    def _asyncpg_url(cls, url: str) -> str:
        return asyncpg_url(url)

    @field_validator("documind_url")
    @classmethod
    def _documind_url(cls, url: str | None) -> str | None:
        if not url:
            return None
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.path.strip("/"):
            raise ValueError("must be only an address, like http://localhost:8000")
        return url.rstrip("/")

    @model_validator(mode="after")
    def _no_plain_http_in_production(self) -> Self:
        # DocuMind's API key travels with every question.
        if self.environment == "production" and (self.documind_url or "").startswith("http:"):
            raise ValueError("DOCUMIND_URL must start with https:// in production")
        return self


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
