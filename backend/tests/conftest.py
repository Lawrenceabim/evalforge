import asyncio
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from evalforge.core.config import get_settings
from evalforge.core.db import create_engine
from evalforge.main import create_app


async def _reset_database() -> None:
    engine = create_engine(get_settings().database_url)
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE users CASCADE"))
    await engine.dispose()


@pytest.fixture
def client() -> Iterator[TestClient]:
    asyncio.run(_reset_database())
    with TestClient(create_app()) as c:
        yield c
