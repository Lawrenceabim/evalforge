import asyncio
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pytest
from fastapi.testclient import TestClient

from evalforge.core.config import get_settings
from evalforge.core.db import create_engine, create_sessionmaker
from evalforge.llm import Completion, LLMClient, ModelCallError
from evalforge.worker import work_once

PASSWORD = "correct horse battery staple"
API_KEY = "sk-test-abcd1234"
CASES = (
    b'{"input": {"question": "2+2?"}, "expected": "4"}\n'
    b'{"input": {"question": "Capital of France?"}, "expected": "Paris"}\n'
)
Q1 = "Answer briefly: 2+2?"
Q2 = "Answer briefly: Capital of France?"


@dataclass
class FakeModel:
    """Stands in for OpenAI/Anthropic. Answers the prompts it knows, fails the rest."""

    answers: dict[str, str] = field(default_factory=dict)
    error: ModelCallError | None = None
    prompts: list[str] = field(default_factory=list)
    keys: list[tuple[str, str]] = field(default_factory=list)
    closed: bool = False

    def factory(self, provider: str, api_key: str) -> LLMClient:
        self.keys.append((provider, api_key))
        return self

    async def complete(
        self, *, model: str, prompt: str, max_tokens: int, temperature: float | None
    ) -> Completion:
        self.prompts.append(prompt)
        if self.error is not None:
            raise self.error
        if "<reference_answer>" in prompt:  # a judge call: grade by a fixed rule
            return Completion(self.judge_verdict(prompt), input_tokens=50, output_tokens=8)
        if prompt not in self.answers:
            raise ModelCallError("Rate limited.")
        return Completion(self.answers[prompt], input_tokens=10, output_tokens=2)

    def judge_verdict(self, prompt: str) -> str:
        answer = prompt.split("<model_answer>")[1].split("</model_answer>")[0]
        if "Paris" in answer or "4" in answer:
            return "PASS\nThe answer matches the reference."
        return "FAIL\nThe answer names the wrong city."

    async def close(self) -> None:
        self.closed = True


def work(model: FakeModel) -> bool:
    """Run the worker for one job, the same way the real process does."""

    async def _work() -> bool:
        engine = create_engine(get_settings().database_url)
        try:
            sessions = create_sessionmaker(engine)
            private_key = os.environ["KEY_ENCRYPTION_PRIVATE_KEY"]
            return await work_once(sessions, private_key, model.factory)
        finally:
            await engine.dispose()

    return asyncio.run(_work())


def start_run(client: TestClient, scorer: str = "exact_match", cases: bytes = CASES) -> str:
    client.cookies.clear()
    client.post("/api/auth/register", json={"email": "ada@evalforge.dev", "password": PASSWORD})
    dataset_id = client.post("/api/datasets", json={"name": "qa"}).json()["id"]
    client.post(
        f"/api/datasets/{dataset_id}/versions",
        files={"file": ("cases.jsonl", cases, "application/jsonl")},
    )
    client.put("/api/provider-keys", json={"provider": "openai", "api_key": API_KEY})
    response = client.post(
        "/api/runs",
        json={
            "dataset_id": dataset_id,
            "version": 1,
            "name": "smoke test",
            "provider": "openai",
            "model": "gpt-4o-mini",
            "prompt_template": "Answer briefly: {question}",
            "scorer": scorer,
        },
    )
    assert response.status_code == 201
    run_id: str = response.json()["id"]
    return run_id


def get_run(client: TestClient, run_id: str) -> dict[str, Any]:
    run: dict[str, Any] = client.get(f"/api/runs/{run_id}").json()
    return run


def get_results(client: TestClient, run_id: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = client.get(f"/api/runs/{run_id}/results").json()
    return results


def test_worker_answers_every_item(client: TestClient, sql: Callable[[str], Any]) -> None:
    run_id = start_run(client)
    model = FakeModel(answers={Q1: "4", Q2: "Paris"})

    assert work(model) is True

    assert model.keys == [("openai", API_KEY)]  # the key was decrypted correctly
    assert model.closed
    run = get_run(client, run_id)
    assert run["status"] == "succeeded"
    assert (run["completed_count"], run["failed_count"], run["passed_count"]) == (
        2,
        0,
        2,
    )
    assert run["started_at"] is not None and run["finished_at"] is not None
    results = get_results(client, run_id)
    assert [r["output"] for r in results] == ["4", "Paris"]
    assert [r["passed"] for r in results] == [True, True]
    assert results[0]["input_tokens"] == 10
    assert results[0]["latency_ms"] is not None
    assert sql("SELECT status FROM jobs") == "done"
    assert work(model) is False  # nothing left to do


def test_one_failed_item_does_not_stop_the_run(client: TestClient) -> None:
    run_id = start_run(client)

    work(FakeModel(answers={Q1: "4"}))

    run = get_run(client, run_id)
    assert run["status"] == "succeeded"
    assert (run["completed_count"], run["failed_count"]) == (1, 1)
    results = get_results(client, run_id)
    assert [r["status"] for r in results] == ["succeeded", "failed"]
    assert results[1]["error"] == "Rate limited."
    assert [r["passed"] for r in results] == [True, None]  # a failed call isn't scored


def test_wrong_answers_are_scored_as_failing(client: TestClient) -> None:
    run_id = start_run(client)

    work(FakeModel(answers={Q1: "4", Q2: "Lyon"}))

    run = get_run(client, run_id)
    assert (run["completed_count"], run["passed_count"]) == (2, 1)
    assert [r["passed"] for r in get_results(client, run_id)] == [True, False]


def test_a_rejected_key_stops_the_whole_run(client: TestClient, sql: Callable[[str], Any]) -> None:
    run_id = start_run(client)

    work(FakeModel(error=ModelCallError("OpenAI rejected your API key.", fatal=True)))

    run = get_run(client, run_id)
    assert run["status"] == "failed"
    assert run["error"] == "OpenAI rejected your API key."
    assert (run["completed_count"], run["failed_count"]) == (0, 2)
    assert [r["status"] for r in get_results(client, run_id)] == ["failed", "failed"]
    assert sql("SELECT status FROM jobs") == "done"  # no point retrying a bad key


def test_worker_picks_up_where_it_left_off(client: TestClient, sql: Callable[[str], Any]) -> None:
    run_id = start_run(client)
    # Pretend an earlier attempt answered the first item, then crashed.
    sql("UPDATE run_results SET status = 'succeeded', output = '4' WHERE position = 0")
    sql("UPDATE runs SET completed_count = 1")
    model = FakeModel(answers={Q2: "Paris"})

    work(model)

    assert model.prompts == [Q2]  # the first item wasn't paid for twice
    run = get_run(client, run_id)
    assert (run["status"], run["completed_count"]) == ("succeeded", 2)


def test_a_crash_puts_the_job_back_for_a_retry(
    client: TestClient, sql: Callable[[str], Any]
) -> None:
    run_id = start_run(client)

    def broken_factory(provider: str, api_key: str) -> LLMClient:
        raise RuntimeError("boom")

    model = FakeModel()
    model.factory = broken_factory  # type: ignore[method-assign]
    work(model)

    assert sql("SELECT status FROM jobs") == "queued"
    assert "boom" in sql("SELECT last_error FROM jobs")
    assert get_run(client, run_id)["status"] == "running"


def test_llm_judge_grades_each_answer(client: TestClient) -> None:
    run_id = start_run(client, scorer="llm_judge")

    work(FakeModel(answers={Q1: "The answer is **4**.", Q2: "I think it's Lyon."}))

    run = get_run(client, run_id)
    assert run["scorer"] == "llm_judge"
    assert (run["completed_count"], run["passed_count"]) == (2, 1)
    results = get_results(client, run_id)
    assert [r["passed"] for r in results] == [True, False]
    assert results[0]["judge_reason"] == "The answer matches the reference."
    assert results[1]["judge_reason"] == "The answer names the wrong city."
    assert [(r["judge_input_tokens"], r["judge_output_tokens"]) for r in results] == [(50, 8)] * 2
    # gpt-4o-mini: $0.15 in, $0.60 out per million, for the answer (10, 2) and the judge (50, 8).
    assert results[0]["cost_usd"] == pytest.approx((60 * 0.15 + 10 * 0.60) / 1_000_000)


def test_other_scorers_leave_judge_reason_empty(client: TestClient) -> None:
    run_id = start_run(client)

    work(FakeModel(answers={Q1: "4", Q2: "Paris"}))

    assert [r["judge_reason"] for r in get_results(client, run_id)] == [None, None]


def test_judge_is_not_asked_when_no_answer_is_expected(client: TestClient) -> None:
    cases = b'{"input": {"question": "2+2?"}, "expected": []}\n'
    run_id = start_run(client, scorer="llm_judge", cases=cases)
    model = FakeModel(answers={Q1: "4"})

    work(model)

    assert model.prompts == [Q1]
    assert get_results(client, run_id)[0]["passed"] is None
