"""The numbers at the top of a report, worked out from a run's results."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from evalforge.runs.schemas import ResultOut


@dataclass(frozen=True)
class Agreement:
    """How a run's scorer compares with the person who rated the same answers."""

    rated: int  # answers that have both verdicts
    agreed: int
    wrongly_passed: int  # the scorer passed it, the person didn't
    wrongly_failed: int


@dataclass(frozen=True)
class Summary:
    passed: int
    scored: int
    errors: int
    latency_p50: int | None
    latency_p95: int | None
    input_tokens: int
    output_tokens: int
    cost_usd: float | None  # None = unknown, never zero
    cost_missing: int  # calls that were made but aren't in cost_usd
    agreement: Agreement


def percentile(values: Sequence[int], p: int) -> int | None:
    """Nearest rank: always a latency that really happened, never one in between."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def _missing_calls(result: ResultOut) -> int:
    """Answers without a cost, and judge calls whose tokens weren't recorded (older runs)."""
    if result.status != "succeeded":
        return 0
    answer = result.cost_usd is None
    judge = result.judge_reason is not None and result.judge_input_tokens is None
    return int(answer) + int(judge)


def summarise(results: Sequence[ResultOut]) -> Summary:
    latencies = [r.latency_ms for r in results if r.latency_ms is not None]
    costs = [r.cost_usd for r in results if r.cost_usd is not None]
    both = [r for r in results if r.passed is not None and r.human_passed is not None]
    return Summary(
        passed=sum(r.passed is True for r in results),
        scored=sum(r.passed is not None for r in results),
        errors=sum(r.status == "failed" for r in results),
        latency_p50=percentile(latencies, 50),
        latency_p95=percentile(latencies, 95),
        input_tokens=sum((r.input_tokens or 0) + (r.judge_input_tokens or 0) for r in results),
        output_tokens=sum((r.output_tokens or 0) + (r.judge_output_tokens or 0) for r in results),
        cost_usd=sum(costs) if costs else None,
        cost_missing=sum(_missing_calls(r) for r in results),
        agreement=Agreement(
            rated=len(both),
            agreed=sum(r.passed == r.human_passed for r in both),
            wrongly_passed=sum(bool(r.passed) and not r.human_passed for r in both),
            wrongly_failed=sum(not r.passed and bool(r.human_passed) for r in both),
        ),
    )
