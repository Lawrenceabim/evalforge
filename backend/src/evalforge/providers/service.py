import uuid
from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.core.crypto import seal_api_key
from evalforge.core.errors import NotFoundError
from evalforge.providers.models import ProviderKey


async def save_key(
    db: AsyncSession, workspace_id: uuid.UUID, provider: str, api_key: str, public_key: str
) -> ProviderKey:
    sealed = {
        "ciphertext": seal_api_key(public_key, workspace_id, api_key),
        "last_four": api_key[-4:],
    }
    stmt = (
        insert(ProviderKey)
        .values(workspace_id=workspace_id, provider=provider, **sealed)
        .on_conflict_do_update(
            index_elements=["workspace_id", "provider"],
            set_={**sealed, "created_at": func.now()},
        )
        .returning(ProviderKey)
    )
    return (await db.scalars(stmt)).one()


async def list_keys(db: AsyncSession, workspace_id: uuid.UUID) -> Sequence[ProviderKey]:
    result = await db.scalars(
        select(ProviderKey)
        .where(ProviderKey.workspace_id == workspace_id)
        .order_by(ProviderKey.provider)
    )
    return result.all()


async def delete_key(db: AsyncSession, workspace_id: uuid.UUID, key_id: uuid.UUID) -> None:
    deleted = await db.scalar(
        delete(ProviderKey)
        .where(ProviderKey.id == key_id, ProviderKey.workspace_id == workspace_id)
        .returning(ProviderKey.id)
    )
    if deleted is None:
        raise NotFoundError("Key not found.")
