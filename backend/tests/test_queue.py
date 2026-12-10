from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from evalforge.core.config import get_settings
from evalforge.core.db import create_engine, create_sessionmaker
from evalforge.jobs.models import Job
from evalforge.jobs.queue import claim, enqueue, fail

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = create_engine(get_settings().database_url)
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE jobs"))
    yield create_sessionmaker(engine)
    await engine.dispose()


async def make_ready(db: AsyncSession) -> None:
    """Skip any retry backoff so the test doesn't have to wait."""
    await db.execute(update(Job).values(run_after=func.now()))


async def test_claim_takes_a_queued_job_once(sessions: Sessions) -> None:
    async with sessions() as db:
        enqueue(db, "test", {"n": 1})
        await db.commit()
    async with sessions() as db:
        job = await claim(db)
        await db.commit()
    assert job is not None
    assert job.status == "running"
    assert job.attempts == 1
    assert job.payload == {"n": 1}
    async with sessions() as db:
        assert await claim(db) is None


async def test_two_workers_never_get_the_same_job(sessions: Sessions) -> None:
    async with sessions() as db:
        enqueue(db, "test", {"n": 1})
        enqueue(db, "test", {"n": 2})
        await db.commit()
    async with sessions() as worker_a, sessions() as worker_b:
        job_a = await claim(worker_a)  # worker A's transaction is still open, holding its lock
        job_b = await claim(worker_b)
        assert job_a is not None
        assert job_b is not None
        assert job_a.id != job_b.id
        await worker_a.commit()
        await worker_b.commit()


async def test_failed_job_is_retried_then_given_up(sessions: Sessions) -> None:
    async with sessions() as db:
        enqueue(db, "test", {})
        await db.commit()
    for attempt in (1, 2, 3):
        async with sessions() as db:
            await make_ready(db)
            job = await claim(db)
            assert job is not None
            assert job.attempts == attempt
            await fail(db, job, "boom")
            await db.commit()
    async with sessions() as db:
        await make_ready(db)
        assert await claim(db) is None
        assert await db.scalar(select(Job.status)) == "failed"
        assert await db.scalar(select(Job.last_error)) == "boom"


async def test_job_with_expired_lease_is_reclaimed(sessions: Sessions) -> None:
    async with sessions() as db:
        enqueue(db, "test", {})
        await db.commit()
    async with sessions() as db:
        await claim(db)
        await db.commit()
    async with sessions() as db:
        assert await claim(db) is None  # lease still valid: hands off
        await db.execute(update(Job).values(locked_until=func.now() - timedelta(seconds=1)))
        reclaimed = await claim(db)
        assert reclaimed is not None
        assert reclaimed.attempts == 2
