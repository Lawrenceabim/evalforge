import uuid

from fastapi import APIRouter, UploadFile, status

from evalforge.auth.deps import Writer
from evalforge.core.deps import DB
from evalforge.datasets import service
from evalforge.datasets.jsonl import MAX_UPLOAD_BYTES, parse_upload
from evalforge.datasets.schemas import DatasetCreate, DatasetOut, VersionOut
from evalforge.workspaces.deps import CurrentWorkspace

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_dataset(
    body: DatasetCreate, _: Writer, workspace: CurrentWorkspace, db: DB
) -> DatasetOut:
    dataset = await service.create_dataset(db, workspace.id, body.name, body.description)
    await db.commit()
    return DatasetOut.model_validate(dataset)


@router.get("")
async def list_datasets(workspace: CurrentWorkspace, db: DB) -> list[DatasetOut]:
    datasets = await service.list_datasets(db, workspace.id)
    return [DatasetOut.model_validate(d) for d in datasets]


@router.get("/{dataset_id}")
async def get_dataset(dataset_id: uuid.UUID, workspace: CurrentWorkspace, db: DB) -> DatasetOut:
    dataset = await service.get_dataset(db, workspace.id, dataset_id)
    return DatasetOut.model_validate(dataset)


@router.post("/{dataset_id}/versions", status_code=status.HTTP_201_CREATED)
async def upload_version(
    dataset_id: uuid.UUID, file: UploadFile, _: Writer, workspace: CurrentWorkspace, db: DB
) -> VersionOut:
    items = parse_upload(await file.read(MAX_UPLOAD_BYTES + 1))
    version = await service.create_version(db, workspace.id, dataset_id, items)
    await db.commit()
    return VersionOut.model_validate(version)


@router.get("/{dataset_id}/versions")
async def list_versions(
    dataset_id: uuid.UUID, workspace: CurrentWorkspace, db: DB
) -> list[VersionOut]:
    versions = await service.list_versions(db, workspace.id, dataset_id)
    return [VersionOut.model_validate(v) for v in versions]
