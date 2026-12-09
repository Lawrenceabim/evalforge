from collections.abc import Callable

import httpx
from fastapi.testclient import TestClient

PASSWORD = "correct horse battery staple"


def sign_up(client: TestClient, email: str = "ada@evalforge.dev") -> None:
    client.cookies.clear()
    response = client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201


def create(client: TestClient, name: str = "support-qa") -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/datasets", json={"name": name, "description": "Support questions"}
    )
    return response


def test_create_and_list_datasets(client: TestClient) -> None:
    sign_up(client)
    created = create(client)
    assert created.status_code == 201
    assert created.json()["name"] == "support-qa"
    listed = client.get("/api/datasets")
    assert listed.status_code == 200
    assert [d["name"] for d in listed.json()] == ["support-qa"]


def test_duplicate_name_is_409(client: TestClient) -> None:
    sign_up(client)
    create(client)
    assert create(client).status_code == 409


def test_blank_name_is_422(client: TestClient) -> None:
    sign_up(client)
    assert create(client, name="   ").status_code == 422


def test_datasets_require_login(client: TestClient) -> None:
    assert client.get("/api/datasets").status_code == 401


def test_cannot_see_another_users_dataset(client: TestClient) -> None:
    sign_up(client, "alice@evalforge.dev")
    dataset_id = create(client).json()["id"]
    sign_up(client, "mallory@evalforge.dev")
    assert client.get(f"/api/datasets/{dataset_id}").status_code == 404
    assert client.get("/api/datasets").json() == []


def test_read_only_session_cannot_create(client: TestClient, sql: Callable[[str], None]) -> None:
    sign_up(client)
    sql("UPDATE sessions SET read_only = true")
    assert create(client).status_code == 403
