"""DocuMind as something a run can ask. The HTTP client runs for real, against a fake DocuMind."""

import asyncio
from collections.abc import Callable, Iterator
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from evalforge import llm
from evalforge.core.config import Settings, get_settings
from evalforge.llm import Completion, DocuMindClient, ModelCallError, make_client
from evalforge.main import create_app
from evalforge.runs.scoring import score

PASSWORD = "correct horse battery staple"
KEY = "documind_test_key"
ORG = "0199c1a2-0000-7000-8000-000000000001"
KB = "0199c1a2-0000-7000-8000-000000000002"
MODEL = f"{ORG}/{KB}"

Handler = Callable[[httpx2.Request], httpx2.Response]


def reply(answer: str, *numbers: int) -> httpx2.Response:
    citations = [{"number": number, "quote": "..."} for number in numbers]
    return httpx2.Response(200, json={"answer": answer, "citations": citations})


def ask(handler: Handler, model: str = MODEL) -> Completion:
    async def _ask() -> Completion:
        client = DocuMindClient("http://documind.test", KEY, httpx2.MockTransport(handler))
        try:
            return await client.complete(
                model=model, prompt="How many days?", max_tokens=512, temperature=None
            )
        finally:
            await client.close()

    return asyncio.run(_ask())


@pytest.fixture
def naps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Records how long the client would have waited, without waiting."""
    waited: list[float] = []

    async def sleep(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    return waited


def test_sends_the_question_and_key_to_the_knowledge_base() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return reply("You get 28 days. [1]", 1)

    assert ask(handler).text == "You get 28 days."
    assert seen[0].url == (
        f"http://documind.test/api/v1/organisations/{ORG}/knowledge-bases/{KB}/answers/"
    )
    assert seen[0].headers["Authorization"] == f"Bearer {KEY}"
    assert seen[0].read() == b'{"question":"How many days?"}'


def test_only_real_citation_marks_are_removed() -> None:
    answer = ask(lambda _: reply("Milk is 60 degrees. [1] See form [7]. [2]", 1, 2)).text
    assert answer == "Milk is 60 degrees. See form [7]."


def test_a_citation_mark_cannot_pass_as_the_answer() -> None:
    answer = ask(lambda _: reply("You need a manager. [1]", 1)).text
    assert score("contains", answer, "1") is False


def test_i_dont_know_can_be_the_right_answer() -> None:
    answer = ask(lambda _: reply("I don't know. Nothing in these documents matches.")).text
    assert score("contains", answer, "I don't know") is True
    assert score("contains", answer, "28") is False


@pytest.mark.parametrize("model", ["", KB, f"{MODEL}/x", f"{ORG}/../..", f"{ORG}/{KB}?a=1"])
def test_only_two_ids_reach_the_address(model: str) -> None:
    with pytest.raises(ModelCallError) as info:
        ask(lambda _: pytest.fail("nothing may be sent"), model)
    assert info.value.fatal


@pytest.mark.parametrize(
    ("response", "message", "fatal"),
    [
        (httpx2.Response(401, json={"detail": "x"}), "rejected your API key", True),
        (httpx2.Response(404, json={"detail": "x"}), "no such knowledge base", True),
        (httpx2.Response(400, text="<h1>Bad Request</h1>"), "DJANGO_ALLOWED_HOSTS", True),
        (httpx2.Response(400, json={"question": ["Too long."]}), "Too long.", False),
        (httpx2.Response(503, json={"detail": "Not ready."}), "503: Not ready.", False),
        (httpx2.Response(302, headers={"Location": "http://evil.test"}), "returned 302", False),
        (httpx2.Response(200, text="hello"), "unknown format", False),
        (httpx2.Response(200, json=["hello"]), "unknown format", False),
    ],
)
def test_errors_say_what_to_do(response: httpx2.Response, message: str, fatal: bool) -> None:
    with pytest.raises(ModelCallError, match=message) as info:
        ask(lambda _: response)
    assert info.value.fatal is fatal


@pytest.mark.parametrize(
    ("error", "fatal"),
    [(httpx2.ConnectError("x"), True), (httpx2.ReadTimeout("x"), False)],
)
def test_connection_problems(error: Exception, fatal: bool) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        raise error

    with pytest.raises(ModelCallError) as info:
        ask(handler)
    assert info.value.fatal is fatal


def test_waits_for_the_minute_limit(naps: list[float]) -> None:
    replies = [
        httpx2.Response(429, headers={"Retry-After": "12"}, json={"detail": "Too many."}),
        reply("28 days [1]", 1),
    ]
    assert ask(lambda _: replies.pop(0)).text == "28 days"
    assert naps == [12.0]


def test_the_daily_limit_stops_the_run(naps: list[float]) -> None:
    limit = {"detail": "This organisation has used its 200 answers for today."}
    with pytest.raises(ModelCallError, match="200 answers for today") as info:
        ask(lambda _: httpx2.Response(429, headers={"Retry-After": "40000"}, json=limit))
    assert info.value.fatal
    assert naps == []


def test_does_not_wait_forever(naps: list[float]) -> None:
    with pytest.raises(ModelCallError) as info:
        ask(lambda _: httpx2.Response(429, json={"detail": "Too many."}))
    assert not info.value.fatal
    assert len(naps) == llm.MAX_WAITS


def _settings(**changes: object) -> Settings:
    return Settings(**{**get_settings().model_dump(), **changes})


@pytest.mark.parametrize("url", ["localhost:8000", "ftp://x", "http://x/api", "http://"])
def test_a_bad_address_stops_the_app_at_startup(url: str) -> None:
    with pytest.raises(ValidationError, match="only an address"):
        _settings(documind_url=url)


def test_production_needs_https() -> None:
    with pytest.raises(ValidationError, match="https"):
        _settings(documind_url="http://documind.test", environment="production")
    assert _settings(documind_url="https://documind.test/", environment="production")


# --- Through EvalForge's own API ---


@pytest.fixture
def connected(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """The app of an operator who has set DOCUMIND_URL."""
    monkeypatch.setenv("DOCUMIND_URL", "http://documind.test")
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        yield c
    monkeypatch.undo()
    get_settings.cache_clear()


def sign_up(client: TestClient) -> str:
    client.post("/api/auth/register", json={"email": "ada@evalforge.dev", "password": PASSWORD})
    dataset_id: str = client.post("/api/datasets", json={"name": "qa"}).json()["id"]
    client.post(
        f"/api/datasets/{dataset_id}/versions",
        files={"file": ("c.jsonl", b'{"input": {"question": "?"}, "expected": "28"}')},
    )
    return dataset_id


def save_key(client: TestClient) -> httpx2.Response:
    body = {"provider": "documind", "api_key": KEY}
    response: httpx2.Response = client.put("/api/provider-keys", json=body)
    return response


def start(client: TestClient, dataset_id: str, **changes: Any) -> httpx2.Response:
    body = {
        "dataset_id": dataset_id,
        "version": 1,
        "name": "documind",
        "provider": "documind",
        "model": MODEL,
        "prompt_template": "{question}",
        "scorer": "contains",
        **changes,
    }
    response: httpx2.Response = client.post("/api/runs", json=body)
    return response


def test_without_an_address_documind_is_off(client: TestClient) -> None:
    dataset_id = sign_up(client)
    assert client.get("/api/provider-keys/available").json() == ["anthropic", "openai"]
    assert save_key(client).status_code == 422
    assert start(client, dataset_id).status_code == 422
    with pytest.raises(ModelCallError, match="isn't connected"):
        make_client("documind", KEY)


def test_a_run_can_ask_documind(connected: TestClient) -> None:
    dataset_id = sign_up(connected)
    assert "documind" in connected.get("/api/provider-keys/available").json()
    assert save_key(connected).status_code == 200
    run = start(connected, dataset_id)
    assert run.status_code == 201
    assert run.json()["params"] == {}


def test_what_documind_cannot_do_is_refused_at_the_start(connected: TestClient) -> None:
    dataset_id = sign_up(connected)
    save_key(connected)
    judged = start(connected, dataset_id, scorer="llm_judge")
    assert judged.status_code == 422 and "judge" in judged.json()["detail"]
    assert start(connected, dataset_id, model="qwen").status_code == 422
