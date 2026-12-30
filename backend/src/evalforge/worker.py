"""The worker: takes run_eval jobs off the queue and asks the model about every item.

Start it with:  uv run python -m evalforge.worker

- It only ever touches results that are still 'pending', so if it crashes halfway, the
  next attempt carries on where it stopped instead of paying for the same calls twice.
- Each answer is saved in its own small transaction, so progress shows up live.
- A heartbeat keeps the job's lease alive while a long run is going.
"""

import asyncio
import contextlib
import logging
import signal
import time
import uuid
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from evalforge.core.config import Settings, get_settings
from evalforge.core.crypto import KeyDecryptionError, check_keypair, open_api_key
from evalforge.core.db import create_engine, create_sessionmaker
from evalforge.datasets.models import DatasetItem
from evalforge.jobs.models import Job
from evalforge.jobs.queue import claim, complete, extend_lease, fail
from evalforge.llm import ClientFactory, LLMClient, ModelCallError, make_client
from evalforge.providers.models import ProviderKey
from evalforge.runs.judge import judge
from evalforge.runs.models import Run, RunResult
from evalforge.runs.prompt import MissingVariableError, render
from evalforge.runs.scoring import accepted_answers, score
from evalforge.runs.service import RUN_EVAL_JOB

log = logging.getLogger("evalforge.worker")

Sessions = async_sessionmaker[AsyncSession]

POLL_SECONDS = 1.0
HEARTBEAT_SECONDS = 60.0
CONCURRENCY = 4
# DocuMind's local model answers one question at a time. More at once would only queue there,
# where the wait counts towards its time limit and spoils our latency numbers.
DOCUMIND_CONCURRENCY = 1
FINISHED = ("succeeded", "failed", "cancelled")


async def work_once(
    sessions: Sessions, private_key: str, client_factory: ClientFactory = make_client
) -> bool:
    """Claim and process one job. Returns False if the queue was empty."""
    async with sessions() as db:
        job = await claim(db)
        await db.commit()
    if job is None:
        return False

    heartbeat = asyncio.create_task(keep_alive(sessions, job.id))
    try:
        if job.kind != RUN_EVAL_JOB:
            raise ValueError(f"Unknown job kind: {job.kind}")
        await run_eval(sessions, uuid.UUID(job.payload["run_id"]), private_key, client_factory)
    except Exception as exc:
        log.exception("Job %s failed (attempt %s)", job.id, job.attempts)
        heartbeat.cancel()
        await record_crash(sessions, job, exc)
    else:
        heartbeat.cancel()
        async with sessions() as db:
            await complete(db, job.id)
            await db.commit()
    return True


async def keep_alive(sessions: Sessions, job_id: uuid.UUID) -> None:
    while True:
        await asyncio.sleep(HEARTBEAT_SECONDS)
        async with sessions() as db:
            await extend_lease(db, job_id)
            await db.commit()


async def record_crash(sessions: Sessions, job: Job, exc: Exception) -> None:
    """Something unexpected broke (a bug, the database blipped): retry the job later."""
    async with sessions() as db:
        await fail(db, job, repr(exc))
        if job.attempts >= job.max_attempts and job.kind == RUN_EVAL_JOB:
            await stop_run(db, uuid.UUID(job.payload["run_id"]), "Something went wrong.")
        await db.commit()


async def run_eval(
    sessions: Sessions,
    run_id: uuid.UUID,
    private_key: str,
    client_factory: ClientFactory,
) -> None:
    async with sessions() as db:
        run = await db.get(Run, run_id)
        if run is None or run.status in FINISHED:
            return
        await db.execute(
            update(Run)
            .where(Run.id == run_id)
            .values(status="running", started_at=func.coalesce(Run.started_at, func.now()))
            .execution_options(synchronize_session=False)
        )
        key = await db.scalar(
            select(ProviderKey).where(
                ProviderKey.workspace_id == run.workspace_id,
                ProviderKey.provider == run.provider,
            )
        )
        pending = (
            await db.execute(
                select(RunResult.id, DatasetItem.input, DatasetItem.expected)
                .join(DatasetItem, DatasetItem.id == RunResult.item_id)
                .where(RunResult.run_id == run_id, RunResult.status == "pending")
                .order_by(RunResult.position)
            )
        ).all()
        await db.commit()

    if key is None:
        await finish(sessions, run_id, f"Your {run.provider} API key was removed.")
        return
    try:
        api_key = open_api_key(private_key, run.workspace_id, key.ciphertext)
    except KeyDecryptionError:
        await finish(sessions, run_id, "Your saved API key couldn't be read. Save it again.")
        return

    try:
        client = client_factory(run.provider, api_key)
    except ModelCallError as exc:
        await finish(sessions, run_id, str(exc))
        return
    limit = asyncio.Semaphore(DOCUMIND_CONCURRENCY if run.provider == "documind" else CONCURRENCY)
    stop = asyncio.Event()
    fatal: list[str] = []

    async def evaluate(result_id: uuid.UUID, inputs: dict[str, Any], expected: Any) -> None:
        async with limit:
            if stop.is_set():
                return
            try:
                values = await ask_model(client, run, inputs, expected)
            except ModelCallError as exc:  # only fatal errors get here
                fatal.append(str(exc))
                stop.set()
                return
            await save_result(sessions, run_id, result_id, values)

    try:
        await asyncio.gather(
            *(evaluate(result_id, inputs, expected) for result_id, inputs, expected in pending)
        )
    finally:
        await client.close()
    await finish(sessions, run_id, fatal[0] if fatal else None)


async def ask_model(
    client: LLMClient, run: Run, inputs: dict[str, Any], expected: Any
) -> dict[str, Any]:
    """Call the model for one item. Raises ModelCallError only if the whole run should stop."""
    try:
        prompt = render(run.prompt_template, inputs)
    except MissingVariableError as exc:
        return {"status": "failed", "error": f"Input has no '{exc.args[0]}'."}

    started = time.perf_counter()
    try:
        answer = await client.complete(
            model=run.model,
            prompt=prompt,
            max_tokens=int(run.params.get("max_tokens", 512)),
            temperature=run.params.get("temperature"),
        )
    except ModelCallError as exc:
        if exc.fatal:
            raise
        return {"status": "failed", "error": str(exc)}
    latency_ms = answer.latency_ms
    if latency_ms is None:
        latency_ms = round((time.perf_counter() - started) * 1000)
    values: dict[str, Any] = {
        "status": "succeeded",
        "output": answer.text,
        "latency_ms": latency_ms,
        "input_tokens": answer.input_tokens,
        "output_tokens": answer.output_tokens,
    }
    if run.scorer == "llm_judge":
        if not accepted_answers(expected):  # nothing to grade against
            values["passed"] = None
        else:
            verdict = await judge(client, run.model, prompt, expected, answer.text)
            values["passed"] = verdict.passed
            values["judge_reason"] = verdict.reason
            values["judge_input_tokens"] = verdict.input_tokens
            values["judge_output_tokens"] = verdict.output_tokens
    else:
        values["passed"] = score(run.scorer, answer.text, expected)
    return values


async def save_result(
    sessions: Sessions, run_id: uuid.UUID, result_id: uuid.UUID, values: dict[str, Any]
) -> None:
    async with sessions() as db:
        saved = await db.scalar(
            update(RunResult)
            .where(RunResult.id == result_id, RunResult.status == "pending")
            .values(**values)
            .returning(RunResult.id)
            .execution_options(synchronize_session=False)
        )
        if saved is not None:  # only count it once, even if two workers raced on it
            if values["status"] == "succeeded":
                bump = {"completed_count": Run.completed_count + 1}
                if values["passed"]:
                    bump["passed_count"] = Run.passed_count + 1
            else:
                bump = {"failed_count": Run.failed_count + 1}
            await db.execute(
                update(Run)
                .where(Run.id == run_id)
                .values(**bump)
                .execution_options(synchronize_session=False)
            )
        await db.commit()


async def finish(sessions: Sessions, run_id: uuid.UUID, error: str | None) -> None:
    async with sessions() as db:
        if error is None:
            await db.execute(
                update(Run)
                .where(Run.id == run_id)
                .values(status="succeeded", finished_at=func.now())
                .execution_options(synchronize_session=False)
            )
        else:
            await stop_run(db, run_id, error)
        await db.commit()


async def stop_run(db: AsyncSession, run_id: uuid.UUID, error: str) -> None:
    """Mark the run failed, and every item it didn't get to as failed with the same reason."""
    skipped = (
        await db.scalars(
            update(RunResult)
            .where(RunResult.run_id == run_id, RunResult.status == "pending")
            .values(status="failed", error=error)
            .returning(RunResult.id)
            .execution_options(synchronize_session=False)
        )
    ).all()
    await db.execute(
        update(Run)
        .where(Run.id == run_id)
        .values(
            status="failed",
            error=error,
            finished_at=func.now(),
            failed_count=Run.failed_count + len(skipped),
        )
        .execution_options(synchronize_session=False)
    )


async def run_forever(sessions: Sessions, private_key: str, stopping: asyncio.Event) -> None:
    """Take jobs until `stopping` is set. Used by the worker process and, on hosts with no
    separate worker (free plans), by the API process itself (RUN_WORKER=true)."""
    log.info("Worker started. Waiting for jobs.")
    while not stopping.is_set():
        try:
            busy = await work_once(sessions, private_key)
        except Exception:
            # e.g. the database is briefly unreachable: log it, wait, and try again.
            log.exception("Worker loop error.")
            busy = False
        if not busy:
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stopping.wait(), POLL_SECONDS)
    log.info("Worker stopped.")


def require_private_key(settings: Settings) -> str:
    if settings.key_encryption_private_key is None:
        raise SystemExit("KEY_ENCRYPTION_PRIVATE_KEY is not set. The worker needs it.")
    private_key = settings.key_encryption_private_key.get_secret_value()
    try:
        check_keypair(settings.key_encryption_public_key, private_key)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    return private_key


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    private_key = require_private_key(settings)

    engine = create_engine(settings.database_url)
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopping.set)
    try:
        await run_forever(create_sessionmaker(engine), private_key, stopping)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
