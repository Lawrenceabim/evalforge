import csv
import io
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_worker import Q1, Q2, FakeModel, get_results, get_run, start_run, work

from evalforge.runs.report import filename, money
from evalforge.runs.schemas import ResultOut
from evalforge.runs.summary import percentile, summarise


@pytest.fixture
def run_id(client: TestClient) -> str:
    """A finished judge run: item 1 passed, item 2 failed."""
    run_id = start_run(client, scorer="llm_judge")
    work(FakeModel(answers={Q1: "4", Q2: "Lyon"}))
    return run_id


def rate(client: TestClient, run_id: str, position: int, passed: bool, note: str = "") -> int:
    url = f"/api/runs/{run_id}/results/{position}/rating"
    return client.put(url, json={"passed": passed, "note": note}).status_code


# --- Ratings ---


def test_rating_is_saved_next_to_the_verdict_without_changing_it(
    client: TestClient, run_id: str
) -> None:
    before = get_run(client, run_id)
    assert rate(client, run_id, 1, True, "  Lyon is fine here. ") == 204
    result = get_results(client, run_id)[1]
    assert (result["human_passed"], result["human_note"]) == (True, "Lyon is fine here.")
    assert result["passed"] is False
    assert get_run(client, run_id) == before


def test_rating_can_be_changed_and_cleared(client: TestClient, run_id: str) -> None:
    rate(client, run_id, 0, True, "ok")
    rate(client, run_id, 0, False)
    result = get_results(client, run_id)[0]
    assert (result["human_passed"], result["human_note"]) == (False, None)
    assert client.delete(f"/api/runs/{run_id}/results/0/rating").status_code == 204
    assert get_results(client, run_id)[0]["human_passed"] is None


def test_only_answers_can_be_rated(client: TestClient) -> None:
    run_id = start_run(client)
    assert rate(client, run_id, 0, True) == 409  # still pending
    assert rate(client, run_id, 99, True) == 404


def test_demo_visitors_can_download_but_not_rate(
    client: TestClient, run_id: str, sql: Callable[[str], Any]
) -> None:
    sql("UPDATE sessions SET read_only = true")
    assert rate(client, run_id, 0, True) == 403
    assert client.delete(f"/api/runs/{run_id}/results/0/rating").status_code == 403
    assert client.get(f"/api/runs/{run_id}/report.html").status_code == 200


def test_another_user_can_neither_rate_nor_download(client: TestClient, run_id: str) -> None:
    client.cookies.clear()
    account = {"email": "mallory@evalforge.dev", "password": "correct horse battery staple"}
    client.post("/api/auth/register", json=account)
    assert rate(client, run_id, 0, False) == 404
    assert client.get(f"/api/runs/{run_id}/report.html").status_code == 404
    assert client.get(f"/api/runs/{run_id}/results.csv").status_code == 404


# --- Summary ---


def result(**changes: Any) -> ResultOut:
    values: dict[str, Any] = {
        **dict.fromkeys(ResultOut.model_fields),
        "position": 0,
        "input": {"question": "q"},
        "status": "succeeded",
        **changes,
    }
    return ResultOut(**values)


def test_agreement_counts_only_answers_with_both_verdicts() -> None:
    pairs = [(True, True), (True, False), (False, True), (False, False), (True, None), (None, True)]
    a = summarise([result(passed=p, human_passed=h) for p, h in pairs]).agreement
    assert (a.rated, a.agreed, a.wrongly_passed, a.wrongly_failed) == (4, 2, 1, 1)


def test_cost_is_unknown_when_nothing_has_a_price() -> None:
    summary = summarise([result(), result()])
    assert (summary.cost_usd, summary.cost_missing) == (None, 2)


def test_judge_calls_from_before_tokens_were_saved_are_reported_as_missing() -> None:
    summary = summarise([result(cost_usd=0.5, judge_reason="Fine.")])
    assert (summary.cost_usd, summary.cost_missing) == (0.5, 1)


def test_percentile_is_a_real_value() -> None:
    assert percentile([], 50) is None
    assert percentile([30, 10, 20], 50) == 20
    assert percentile([30, 10, 20], 95) == 30


# --- Downloads ---


def test_html_report_shows_the_summary(client: TestClient, run_id: str) -> None:
    rate(client, run_id, 0, True)
    rate(client, run_id, 1, True)
    response = client.get(f"/api/runs/{run_id}/report.html")
    disposition = response.headers["content-disposition"]
    assert disposition == 'attachment; filename="evalforge-smoke-test.html"'
    assert "1 of 2 passed" in response.text
    assert "1 of 2 rated, 0 wrongly passed, 1 wrongly failed" in response.text
    assert "&lt;$0.0001" in response.text  # 120 tokens in all on gpt-4o-mini
    assert response.text.index("Lyon") < response.text.index("2+2?")  # misses first


def test_html_report_escapes_what_the_model_wrote(client: TestClient) -> None:
    run_id = start_run(client)
    work(FakeModel(answers={Q1: "<script>alert(1)</script>", Q2: "Paris"}))
    page = client.get(f"/api/runs/{run_id}/report.html").text
    assert "<script" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_csv_has_one_row_per_item_and_defuses_formulas(client: TestClient) -> None:
    run_id = start_run(client)
    work(FakeModel(answers={Q1: '=HYPERLINK("http://evil.example")', Q2: "Paris"}))
    text = client.get(f"/api/runs/{run_id}/results.csv").content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert [(r["item"], r["verdict"]) for r in rows] == [("1", "fail"), ("2", "pass")]
    assert rows[0]["output"] == '\'=HYPERLINK("http://evil.example")'
    assert (rows[1]["output"], rows[1]["human_note"]) == ("Paris", "")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Haiku 5.5 / v2", "evalforge-haiku-5-5-v2.csv"),
        ('x"\r\nSet-Cookie: a=b', "evalforge-x-set-cookie-a-b.csv"),
        ("日本", "evalforge-run.csv"),
    ],
)
def test_filename_is_safe_in_a_header(name: str, expected: str) -> None:
    assert filename(name, "csv") == expected


def test_small_costs_never_look_free() -> None:
    assert [money(x) for x in (0, 0.00001, 0.0123, 4.5)] == ["$0", "<$0.0001", "$0.0123", "$4.50"]
