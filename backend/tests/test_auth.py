import httpx
from fastapi.testclient import TestClient

EMAIL = "ada@evalforge.dev"
PASSWORD = "correct horse battery staple"


def register(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    return response


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    return response


def test_register_creates_user_and_sets_httponly_cookie(client: TestClient) -> None:
    response = register(client)
    assert response.status_code == 201
    assert response.json()["email"] == EMAIL
    assert "password_hash" not in response.json()
    assert "httponly" in response.headers["set-cookie"].lower()


def test_register_rejects_duplicate_email_case_insensitively(client: TestClient) -> None:
    register(client)
    response = register(client, email="ADA@evalforge.dev")
    assert response.status_code == 409


def test_register_rejects_short_password(client: TestClient) -> None:
    assert register(client, password="short").status_code == 422


def test_login_with_correct_password(client: TestClient) -> None:
    register(client)
    client.cookies.clear()
    response = login(client)
    assert response.status_code == 200
    assert "evalforge_session" in response.headers["set-cookie"]


def test_wrong_password_and_unknown_email_look_identical(client: TestClient) -> None:
    register(client)
    wrong = login(client, password="not the right password")
    unknown = login(client, email="nobody@evalforge.dev")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


def test_logout_expires_cookie(client: TestClient) -> None:
    register(client)
    response = client.post("/api/auth/logout")
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
