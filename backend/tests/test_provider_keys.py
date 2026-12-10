from collections.abc import Callable

import httpx2 as httpx
from fastapi.testclient import TestClient

PASSWORD = "correct horse battery staple"


def sign_up(client: TestClient, email: str = "ada@evalforge.dev") -> None:
    client.cookies.clear()
    response = client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201


def save(
    client: TestClient, provider: str = "openai", api_key: str = "sk-test-abcd1234"
) -> httpx.Response:
    response: httpx.Response = client.put(
        "/api/provider-keys", json={"provider": provider, "api_key": api_key}
    )
    return response


def test_saved_key_is_never_sent_back(client: TestClient) -> None:
    sign_up(client)
    response = save(client)
    assert response.status_code == 200
    assert response.json()["last_four"] == "1234"
    assert "sk-test" not in response.text
    listed = client.get("/api/provider-keys")
    assert "sk-test" not in listed.text
    assert [k["provider"] for k in listed.json()] == ["openai"]


def test_saving_again_replaces_the_key(client: TestClient) -> None:
    sign_up(client)
    save(client)
    save(client, api_key="sk-test-new-9999")
    assert [k["last_four"] for k in client.get("/api/provider-keys").json()] == ["9999"]


def test_unknown_provider_is_422(client: TestClient) -> None:
    sign_up(client)
    assert save(client, provider="gemini").status_code == 422


def test_validation_error_does_not_echo_the_key(client: TestClient) -> None:
    sign_up(client)
    response = save(client, api_key="sk-1")
    assert response.status_code == 422
    assert "sk-1" not in response.text


def test_delete_key(client: TestClient) -> None:
    sign_up(client)
    key_id = save(client).json()["id"]
    assert client.delete(f"/api/provider-keys/{key_id}").status_code == 204
    assert client.get("/api/provider-keys").json() == []


def test_cannot_delete_another_users_key(client: TestClient) -> None:
    sign_up(client, "alice@evalforge.dev")
    key_id = save(client).json()["id"]
    sign_up(client, "mallory@evalforge.dev")
    assert client.delete(f"/api/provider-keys/{key_id}").status_code == 404


def test_read_only_session_cannot_save_keys(client: TestClient, sql: Callable[[str], None]) -> None:
    sign_up(client)
    sql("UPDATE sessions SET read_only = true")
    assert save(client).status_code == 403
