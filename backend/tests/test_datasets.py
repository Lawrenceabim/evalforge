from collections.abc import Callable

import httpx2 as httpx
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


GOOD_FILE = (
    b'{"input": {"question": "2+2?"}, "expected": "4"}\n'
    b"\n"
    b'{"input": {"question": "Capital of France?"}, "expected": "Paris"}\n'
)


def upload(client: TestClient, dataset_id: str, content: bytes = GOOD_FILE) -> httpx.Response:
    response: httpx.Response = client.post(
        f"/api/datasets/{dataset_id}/versions",
        files={"file": ("cases.jsonl", content, "application/jsonl")},
    )
    return response


def test_each_upload_creates_the_next_version(client: TestClient) -> None:
    sign_up(client)
    dataset_id = create(client).json()["id"]
    first = upload(client, dataset_id)
    assert first.status_code == 201
    assert first.json()["version"] == 1
    assert first.json()["item_count"] == 2
    assert upload(client, dataset_id).json()["version"] == 2
    versions = client.get(f"/api/datasets/{dataset_id}/versions").json()
    assert [v["version"] for v in versions] == [2, 1]


def test_bad_file_is_422_with_line_number(client: TestClient) -> None:
    sign_up(client)
    dataset_id = create(client).json()["id"]
    response = upload(client, dataset_id, b'{"input": {}}\n{"expected": "x"}\n')
    assert response.status_code == 422
    assert "Line 2" in response.json()["detail"]


def test_cannot_upload_to_another_users_dataset(client: TestClient) -> None:
    sign_up(client, "alice@evalforge.dev")
    dataset_id = create(client).json()["id"]
    sign_up(client, "mallory@evalforge.dev")
    assert upload(client, dataset_id).status_code == 404


def test_items_are_paged_with_a_cursor(client: TestClient) -> None:
    sign_up(client)
    dataset_id = create(client).json()["id"]
    upload(client, dataset_id)
    url = f"/api/datasets/{dataset_id}/versions/1/items"

    first = client.get(url, params={"limit": 1}).json()
    assert [i["expected"] for i in first["items"]] == ["4"]
    assert first["next_cursor"] == 0

    second = client.get(url, params={"limit": 1, "after": first["next_cursor"]}).json()
    assert [i["expected"] for i in second["items"]] == ["Paris"]
    assert second["items"][0]["metadata"] == {}
    assert second["next_cursor"] is None


def test_missing_version_is_404(client: TestClient) -> None:
    sign_up(client)
    dataset_id = create(client).json()["id"]
    assert client.get(f"/api/datasets/{dataset_id}/versions/99/items").status_code == 404
