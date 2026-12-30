import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.core.errors import ConflictError, DomainError, NotFoundError
from evalforge.datasets.models import DatasetItem, DatasetVersion
from evalforge.datasets.service import get_dataset
from evalforge.jobs.queue import enqueue
from evalforge.llm import is_knowledge_base
from evalforge.providers.models import ProviderKey
from evalforge.runs.models import Run, RunResult
from evalforge.runs.pricing import Price, call_cost, price_of
from evalforge.runs.prompt import placeholders
from evalforge.runs.schemas import RatingIn, ResultOut, RunCreate

RUN_EVAL_JOB = "run_eval"


class InvalidRunError(DomainError):
    status_code = 422
    title = "Run can't start"


async def create_run(db: AsyncSession, workspace_id: uuid.UUID, body: RunCreate) -> Run:
    """Save the run, one pending result per item, and its job, all in one transaction."""
    dataset = await get_dataset(db, workspace_id, body.dataset_id)
    version = await db.scalar(
        select(DatasetVersion).where(
            DatasetVersion.dataset_id == dataset.id,
            DatasetVersion.version == body.version,
        )
    )
    if version is None:
        raise NotFoundError("Version not found.")

    if body.provider == "anthropic" and body.temperature is not None:
        raise InvalidRunError("Current Claude models don't take a temperature. Leave it empty.")

    params: dict[str, Any] = {"temperature": body.temperature, "max_tokens": body.max_tokens}
    if body.provider == "documind":
        if not is_knowledge_base(body.model):
            raise InvalidRunError(
                "For DocuMind, the model is '<organisation id>/<knowledge base id>'."
            )
        if body.scorer == "llm_judge":
            raise InvalidRunError(
                "DocuMind only answers from its documents, so it can't be the judge. "
                "Use contains or exact match."
            )
        params = {}  # DocuMind has its own model settings

    has_key = await db.scalar(
        select(ProviderKey.id).where(
            ProviderKey.workspace_id == workspace_id,
            ProviderKey.provider == body.provider,
        )
    )
    if has_key is None:
        raise InvalidRunError(f"Add your {body.provider} API key in Settings first.")

    items = (
        await db.scalars(
            select(DatasetItem)
            .where(DatasetItem.version_id == version.id)
            .order_by(DatasetItem.position)
        )
    ).all()

    # Fail fast: catch a typo'd {placeholder} now, not as 5,000 failed model calls later.
    needed = placeholders(body.prompt_template)
    for item in items:
        missing = needed.difference(item.input)
        if missing:
            names = ", ".join(sorted(missing))
            raise InvalidRunError(f"Item {item.position + 1} has no '{names}' in its input.")

    run = Run(
        workspace_id=workspace_id,
        dataset_version=version,
        name=body.name,
        provider=body.provider,
        model=body.model,
        prompt_template=body.prompt_template,
        params=params,
        scorer=body.scorer,
        item_count=len(items),
    )
    db.add(run)
    await db.flush()
    await db.refresh(run)
    await db.execute(
        insert(RunResult),
        [{"run_id": run.id, "item_id": item.id, "position": item.position} for item in items],
    )
    enqueue(db, RUN_EVAL_JOB, {"run_id": str(run.id)})
    return run


async def list_runs(db: AsyncSession, workspace_id: uuid.UUID) -> Sequence[Run]:
    result = await db.scalars(
        select(Run).where(Run.workspace_id == workspace_id).order_by(Run.created_at.desc())
    )
    return result.all()


async def get_run(db: AsyncSession, workspace_id: uuid.UUID, run_id: uuid.UUID) -> Run:
    run = await db.scalar(select(Run).where(Run.id == run_id, Run.workspace_id == workspace_id))
    if run is None:
        raise NotFoundError("Run not found.")
    return run


async def list_results(
    db: AsyncSession, workspace_id: uuid.UUID, run_id: uuid.UUID
) -> list[ResultOut]:
    run = await get_run(db, workspace_id, run_id)
    rows = await db.execute(
        select(RunResult, DatasetItem)
        .join(DatasetItem, DatasetItem.id == RunResult.item_id)
        .where(RunResult.run_id == run.id)
        .order_by(RunResult.position)
    )
    price = price_of(run.provider, run.model)
    return [
        ResultOut(
            position=result.position,
            input=item.input,
            expected=item.expected,
            status=result.status,
            output=result.output,
            error=result.error,
            latency_ms=result.latency_ms,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            passed=result.passed,
            judge_reason=result.judge_reason,
            judge_input_tokens=result.judge_input_tokens,
            judge_output_tokens=result.judge_output_tokens,
            cost_usd=_cost(price, result),
            human_passed=result.human_passed,
            human_note=result.human_note,
        )
        for result, item in rows
    ]


def _cost(price: Price | None, result: RunResult) -> float | None:
    answer = call_cost(price, result.input_tokens, result.output_tokens)
    judge = call_cost(price, result.judge_input_tokens, result.judge_output_tokens)
    return None if answer is None else answer + (judge or 0.0)


async def rate_result(
    db: AsyncSession,
    workspace_id: uuid.UUID,
    run_id: uuid.UUID,
    position: int,
    rating: RatingIn | None,
) -> None:
    """Save a person's verdict on one answer, or clear it with None."""
    run = await get_run(db, workspace_id, run_id)
    result = await db.scalar(
        select(RunResult).where(RunResult.run_id == run.id, RunResult.position == position)
    )
    if result is None:
        raise NotFoundError("Result not found.")
    if result.status != "succeeded":
        raise ConflictError("There is no answer to rate.")
    await db.execute(
        update(RunResult)
        .where(RunResult.id == result.id)
        .values(
            human_passed=rating.passed if rating else None,
            human_note=(rating.note or None) if rating else None,
        )
        .execution_options(synchronize_session=False)
    )
