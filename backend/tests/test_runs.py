from collections.abc import Callable
from typing import Any

import httpx2 as httpx
from fastapi.testclient import TestClient

PASSWORD = "correct horse battery staple"
CASES = (
    b'{"input": {"question": "2+2?"}, "expected": "4"}\n'
    b'{"input": {"question": "Capital of France?"}, "expected": "Paris"}\n'
)


def sign_up(client: TestClient, email: str = "ada@evalforge.dev") -> None:
    client.cookies.clear()
    response = client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201


def make_dataset(client: TestClient) -> str:
    dataset_id: str = client.post("/api/datasets", json={"name": "qa"}).json()["id"]
    upload = client.post(
        f"/api/datasets/{dataset_id}/versions",
        files={"file": ("cases.jsonl", CASES, "application/jsonl")},
    )
    assert upload.status_code == 201
    return dataset_id


def add_key(client: TestClient) -> None:
    response = client.put(
        "/api/provider-keys", json={"provider": "openai", "api_key": "sk-test-abcd1234"}
    )
    assert response.status_code == 200


def start_run(
    client: TestClient, dataset_id: str, template: str = "Answer briefly: {question}"
) -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/runs",
        json={
            "dataset_id": dataset_id,
            "version": 1,
            "name": "smoke test",
            "provider": "openai",
            "model": "gpt-4o-mini",
            "prompt_template": template,
        },
    )
    return response


def test_starting_a_run_saves_pending_results_and_one_job(
    client: TestClient, sql: Callable[[str], Any]
) -> None:
    sign_up(client)
    dataset_id = make_dataset(client)
    add_key(client)
    response = start_run(client, dataset_id)
    assert response.status_code == 201
    run = response.json()
    assert run["status"] == "queued"
    assert run["item_count"] == 2
    assert (run["dataset_id"], run["version"]) == (dataset_id, 1)  # enough to "Run again"
    assert client.get(f"/api/runs/{run['id']}").json()["dataset_id"] == dataset_id
    results = client.get(f"/api/runs/{run['id']}/results").json()
    assert [r["status"] for r in results] == ["pending", "pending"]
    assert [r["expected"] for r in results] == ["4", "Paris"]
    assert sql("SELECT count(*) FROM jobs WHERE kind = 'run_eval'") == 1
    listed = client.get("/api/runs").json()
    assert [(r["id"], r["version"]) for r in listed] == [(run["id"], 1)]


def test_run_needs_a_provider_key(client: TestClient) -> None:
    sign_up(client)
    response = start_run(client, make_dataset(client))
    assert response.status_code == 422
    assert "Settings" in response.json()["detail"]


def test_unknown_placeholder_is_rejected_before_anything_is_saved(
    client: TestClient, sql: Callable[[str], Any]
) -> None:
    sign_up(client)
    dataset_id = make_dataset(client)
    add_key(client)
    response = start_run(client, dataset_id, template="Answer: {answer}")
    assert response.status_code == 422
    assert "Item 1" in response.json()["detail"]
    assert sql("SELECT count(*) FROM runs") == 0
    assert sql("SELECT count(*) FROM jobs") == 0


def test_cannot_see_another_users_run(client: TestClient) -> None:
    sign_up(client, "alice@evalforge.dev")
    dataset_id = make_dataset(client)
    add_key(client)
    run_id = start_run(client, dataset_id).json()["id"]
    sign_up(client, "mallory@evalforge.dev")
    assert client.get(f"/api/runs/{run_id}").status_code == 404
    assert client.get(f"/api/runs/{run_id}/results").status_code == 404
    assert client.get("/api/runs").json() == []


def test_read_only_session_cannot_start_runs(client: TestClient, sql: Callable[[str], Any]) -> None:
    sign_up(client)
    dataset_id = make_dataset(client)
    add_key(client)
    sql("UPDATE sessions SET read_only = true")
    assert start_run(client, dataset_id).status_code == 403


def test_claude_runs_reject_a_temperature(client: TestClient) -> None:
    sign_up(client)
    dataset_id = make_dataset(client)
    client.put("/api/provider-keys", json={"provider": "anthropic", "api_key": "sk-ant-test-wxyz"})
    response = client.post(
        "/api/runs",
        json={
            "dataset_id": dataset_id,
            "version": 1,
            "name": "claude",
            "provider": "anthropic",
            "model": "claude-haiku-5-5",
            "prompt_template": "{question}",
            "temperature": 0.5,
        },
    )
    assert response.status_code == 422
    assert "temperature" in response.json()["detail"]
