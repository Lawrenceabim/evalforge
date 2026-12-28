import uuid

from fastapi import APIRouter, status

from evalforge.auth.deps import Writer
from evalforge.core.deps import DB, AppSettings
from evalforge.providers import service
from evalforge.providers.schemas import Provider, ProviderKeyIn, ProviderKeyOut
from evalforge.workspaces.deps import CurrentWorkspace

router = APIRouter(prefix="/api/provider-keys", tags=["provider keys"])


@router.get("/available")
async def list_available(_: CurrentWorkspace, settings: AppSettings) -> list[Provider]:
    """The providers this server can call. DocuMind only counts if the operator connected one."""
    return service.available_providers(settings)


@router.get("")
async def list_keys(workspace: CurrentWorkspace, db: DB) -> list[ProviderKeyOut]:
    keys = await service.list_keys(db, workspace.id)
    return [ProviderKeyOut.model_validate(k) for k in keys]


@router.put("")
async def save_key(
    body: ProviderKeyIn, _: Writer, workspace: CurrentWorkspace, db: DB, settings: AppSettings
) -> ProviderKeyOut:
    service.require_available(settings, body.provider)
    api_key = body.api_key.get_secret_value().strip()
    key = await service.save_key(
        db, workspace.id, body.provider, api_key, settings.key_encryption_public_key
    )
    await db.commit()
    return ProviderKeyOut.model_validate(key)


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_key(key_id: uuid.UUID, _: Writer, workspace: CurrentWorkspace, db: DB) -> None:
    await service.delete_key(db, workspace.id, key_id)
    await db.commit()
