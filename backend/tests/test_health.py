from fastapi.testclient import TestClient

from evalforge.core.config import Settings
from evalforge.main import create_app

# Nothing listens on port 1, so connections fail fast and predictably.
UNREACHABLE_DB = "postgresql+asyncpg://evalforge:evalforge@localhost:1/evalforge"


def make_client(database_url: str = UNREACHABLE_DB) -> TestClient:
    return TestClient(create_app(Settings(environment="test", database_url=database_url)))


def test_healthz_returns_ok_without_database() -> None:
    response = make_client().get("/api/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_returns_503_when_database_unreachable() -> None:
    response = make_client().get("/api/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unreachable"}
