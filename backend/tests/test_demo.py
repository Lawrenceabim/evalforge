from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from evalforge.core.config import Settings, get_settings
from evalforge.main import create_app

DEMO = "demo@evalforge.dev"
PASSWORD = "correct horse battery staple"


@pytest.fixture
def demo_client(client: TestClient) -> Iterator[TestClient]:
    """The normal app, with DEMO_EMAIL pointing at an account that has one dataset."""
    app = create_app()
    settings = get_settings().model_copy(update={"demo_email": DEMO})
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as c:
        c.post("/api/auth/register", json={"email": DEMO, "password": PASSWORD})
        c.post("/api/datasets", json={"name": "world capitals"})
        c.cookies.clear()
        yield c


def test_demo_is_off_unless_configured(client: TestClient) -> None:
    assert client.post("/api/auth/demo").status_code == 404


def test_demo_session_can_look_but_not_touch(demo_client: TestClient) -> None:
    response = demo_client.post("/api/auth/demo")
    assert response.status_code == 200
    assert response.json()["email"] == DEMO
    assert response.json()["read_only"] is True

    me = demo_client.get("/api/auth/me").json()
    assert me["read_only"] is True
    datasets = demo_client.get("/api/datasets")
    assert [d["name"] for d in datasets.json()] == ["world capitals"]
    assert demo_client.post("/api/datasets", json={"name": "spam"}).status_code == 403
    key = {"provider": "anthropic", "api_key": "sk-ant-test-1234"}
    assert demo_client.put("/api/provider-keys", json=key).status_code == 403


def test_normal_login_is_not_read_only(demo_client: TestClient) -> None:
    demo_client.post("/api/auth/login", json={"email": DEMO, "password": PASSWORD})
    assert demo_client.get("/api/auth/me").json()["read_only"] is False


def test_demo_account_missing_is_a_clean_404(client: TestClient) -> None:
    app = create_app()
    settings: Settings = get_settings().model_copy(update={"demo_email": "nobody@x.dev"})
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as c:
        response = c.post("/api/auth/demo")
    assert response.status_code == 404
    assert response.json()["detail"] == "The demo isn't available right now."
