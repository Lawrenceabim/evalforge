from fastapi.testclient import TestClient

from evalforge.core.config import Settings
from evalforge.main import create_app


def test_healthz_returns_ok() -> None:
    client = TestClient(create_app(Settings(environment="test")))

    response = client.get("/api/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
