"""A small, reliable job queue on top of Postgres (see ADR 0002).

- claim() uses FOR UPDATE SKIP LOCKED, so any number of workers can poll at once
  and each job is handed to exactly one of them.
- A claimed job holds a lease (locked_until). If its worker dies, the lease runs
  out and another worker picks the job up again.
- fail() retries with exponential backoff until max_attempts, then gives up.
"""

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.jobs.models import Job

LEASE = timedelta(minutes=5)
BASE_RETRY_DELAY = timedelta(seconds=10)


def enqueue(db: AsyncSession, kind: str, payload: dict[str, Any]) -> Job:
    """Add a job in the caller's transaction, so it only exists if that transaction commits."""
    job = Job(kind=kind, payload=payload)
    db.add(job)
    return job


async def claim(db: AsyncSession) -> Job | None:
    """Take the next ready job, or None. Commit afterwards to release the row lock."""
    next_job = (
        select(Job.id)
        .where(
            or_(
                and_(Job.status == "queued", Job.run_after <= func.now()),
                and_(Job.status == "running", Job.locked_until < func.now()),
            )
        )
        .order_by(Job.run_after)
        .limit(1)
        .with_for_update(skip_locked=True)
        .scalar_subquery()
    )
    return await db.scalar(
        update(Job)
        .where(Job.id == next_job)
        .values(status="running", attempts=Job.attempts + 1, locked_until=func.now() + LEASE)
        .returning(Job)
        .execution_options(synchronize_session=False)
    )


async def extend_lease(db: AsyncSession, job_id: uuid.UUID) -> None:
    """Long jobs call this now and then to say 'still alive, don't hand me to someone else'."""
    await db.execute(
        update(Job)
        .where(Job.id == job_id, Job.status == "running")
        .values(locked_until=func.now() + LEASE)
        .execution_options(synchronize_session=False)
    )


async def complete(db: AsyncSession, job_id: uuid.UUID) -> None:
    await db.execute(
        update(Job)
        .where(Job.id == job_id)
        .values(status="done", locked_until=None)
        .execution_options(synchronize_session=False)
    )


async def fail(db: AsyncSession, job: Job, error: str) -> None:
    """Retry later (10s, 20s, 40s, ...) or, after max_attempts, mark the job failed for good."""
    values: dict[str, Any]
    if job.attempts >= job.max_attempts:
        values = {"status": "failed"}
    else:
        delay = BASE_RETRY_DELAY * 2 ** (job.attempts - 1)
        values = {"status": "queued", "run_after": func.now() + delay}
    await db.execute(
        update(Job)
        .where(Job.id == job.id)
        .values(locked_until=None, last_error=error[:2000], **values)
        .execution_options(synchronize_session=False)
    )
