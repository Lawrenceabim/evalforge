"""Shared test setup.

Tests run against their own database (the app's database name + "_test"), which is
rebuilt from the models at the start of every test session. So running pytest never
touches the data you click around with in the app.
"""

import asyncio
import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

import evalforge.models  # noqa: F401  (registers every table on Base.metadata)
from evalforge.core.config import get_settings
from evalforge.core.crypto import generate_keypair
from evalforge.core.db import Base, create_engine
from evalforge.main import create_app

# Each test run gets its own throwaway keypair, so no real keys are needed.
os.environ["KEY_ENCRYPTION_PUBLIC_KEY"], os.environ["KEY_ENCRYPTION_PRIVATE_KEY"] = (
    generate_keypair()
)


def _test_database_url() -> str:
    url = make_url(get_settings().database_url)
    name = url.database or "evalforge"
    if not name.endswith("_test"):
        name += "_test"
    return url.set(database=name).render_as_string(hide_password=False)


os.environ["DATABASE_URL"] = _test_database_url()
get_settings.cache_clear()


async def _rebuild_test_database() -> None:
    url = make_url(get_settings().database_url)
    server = create_engine(
        url.set(database="postgres").render_as_string(hide_password=False)
    ).execution_options(isolation_level="AUTOCOMMIT")
    async with server.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    await server.dispose()

    engine = create_engine(get_settings().database_url)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    asyncio.run(_rebuild_test_database())


def run_sql(statement: str) -> Any:
    """Run one SQL statement and return the first column of the first row, if there is one."""

    async def _run() -> Any:
        engine = create_engine(get_settings().database_url)
        async with engine.begin() as conn:
            result = await conn.execute(text(statement))
            value = result.scalar() if result.returns_rows else None
        await engine.dispose()
        return value

    return asyncio.run(_run())


@pytest.fixture
def sql() -> Callable[[str], Any]:
    return run_sql


@pytest.fixture
def client() -> Iterator[TestClient]:
    run_sql("TRUNCATE users, jobs CASCADE")
    with TestClient(create_app()) as c:
        yield c
