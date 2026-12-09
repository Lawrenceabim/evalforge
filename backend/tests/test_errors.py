from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from evalforge.core.errors import NotFoundError, register_error_handlers


class Item(BaseModel):
    name: str


def make_client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundError("Dataset 42 does not exist.")

    @app.post("/items")
    async def create_item(item: Item) -> Item:
        return item

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    return TestClient(app, raise_server_exceptions=False)


def test_domain_error_becomes_problem_json() -> None:
    response = make_client().get("/missing")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Not found"
    assert body["detail"] == "Dataset 42 does not exist."
    assert body["instance"] == "/missing"


def test_unknown_route_uses_same_format() -> None:
    response = make_client().get("/does-not-exist")

    assert response.status_code == 404
    assert response.json()["title"] == "Not Found"


def test_validation_error_lists_fields() -> None:
    response = make_client().post("/items", json={})

    assert response.status_code == 422
    assert response.json()["errors"][0]["loc"] == ["body", "name"]


def test_unexpected_error_hides_internal_details() -> None:
    response = make_client().get("/boom")

    assert response.status_code == 500
    assert "secret" not in response.text
