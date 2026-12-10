import asyncio
import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from evalforge.core.config import get_settings
from evalforge.core.crypto import generate_keypair
from evalforge.core.db import create_engine
from evalforge.main import create_app

# Each test run gets its own throwaway keypair, so no real keys are needed.
os.environ["KEY_ENCRYPTION_PUBLIC_KEY"], os.environ["KEY_ENCRYPTION_PRIVATE_KEY"] = (
    generate_keypair()
)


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
