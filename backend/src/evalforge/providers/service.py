import uuid
from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.core.config import Settings
from evalforge.core.crypto import seal_api_key
from evalforge.core.errors import DomainError, NotFoundError
from evalforge.providers.models import ProviderKey
from evalforge.providers.schemas import Provider


class ProviderUnavailableError(DomainError):
    status_code = 422
    title = "Provider not available"


def available_providers(settings: Settings) -> list[Provider]:
    providers: list[Provider] = ["anthropic", "openai"]
    if settings.documind_url:
        providers.append("documind")
    return providers


def require_available(settings: Settings, provider: Provider) -> None:
    if provider not in available_providers(settings):
        raise ProviderUnavailableError("This EvalForge isn't connected to a DocuMind.")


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
