import pytest
from fastapi.testclient import TestClient

from evalforge.core.config import Settings, asyncpg_url, get_settings
from evalforge.main import create_app


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (
            "postgresql://u:p@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://u:p@ep-x.eu-central-1.aws.neon.tech/neondb?ssl=require",
        ),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        (
            "postgresql+asyncpg://u:p@localhost:5432/evalforge",
            "postgresql+asyncpg://u:p@localhost:5432/evalforge",
        ),
    ],
)
def test_any_postgres_url_becomes_an_asyncpg_url(given: str, expected: str) -> None:
    assert asyncpg_url(given) == expected


def test_api_can_run_the_worker_itself() -> None:
    settings = Settings(**{**get_settings().model_dump(), "run_worker": True})
    # Starting and stopping must be clean: the loop starts with the app and ends with it.
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/healthz").status_code == 200


def test_the_worker_inside_the_api_needs_the_private_key() -> None:
    values = {**get_settings().model_dump(), "run_worker": True}
    values["key_encryption_private_key"] = None
    with pytest.raises(SystemExit, match="KEY_ENCRYPTION_PRIVATE_KEY"):
        create_app(Settings(**values))
