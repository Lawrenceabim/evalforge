import uuid
from collections.abc import Sequence

from sqlalchemy import func, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.core.errors import ConflictError, NotFoundError
from evalforge.datasets.jsonl import ItemIn
from evalforge.datasets.models import Dataset, DatasetItem, DatasetVersion


async def create_dataset(
    db: AsyncSession, workspace_id: uuid.UUID, name: str, description: str
) -> Dataset:
    dataset = Dataset(workspace_id=workspace_id, name=name, description=description)
    db.add(dataset)
    try:
        await db.flush()
    except IntegrityError as exc:
        raise ConflictError(f"A dataset named '{name}' already exists.") from exc
    await db.refresh(dataset)
    return dataset


async def list_datasets(db: AsyncSession, workspace_id: uuid.UUID) -> Sequence[Dataset]:
    result = await db.scalars(
        select(Dataset)
        .where(Dataset.workspace_id == workspace_id)
        .order_by(Dataset.created_at.desc())
    )
    return result.all()


async def get_dataset(
    db: AsyncSession, workspace_id: uuid.UUID, dataset_id: uuid.UUID, *, lock: bool = False
) -> Dataset:
    query = select(Dataset).where(Dataset.id == dataset_id, Dataset.workspace_id == workspace_id)
    if lock:
        query = query.with_for_update()
    dataset = await db.scalar(query)
    if dataset is None:
        raise NotFoundError("Dataset not found.")
    return dataset


async def create_version(
    db: AsyncSession, workspace_id: uuid.UUID, dataset_id: uuid.UUID, items: list[ItemIn]
) -> DatasetVersion:
    # Lock the dataset row so two simultaneous uploads can't both become "v2".
    dataset = await get_dataset(db, workspace_id, dataset_id, lock=True)
    latest = await db.scalar(
        select(func.max(DatasetVersion.version)).where(DatasetVersion.dataset_id == dataset.id)
    )
    version = DatasetVersion(
        dataset_id=dataset.id, version=(latest or 0) + 1, item_count=len(items)
    )
    db.add(version)
    await db.flush()
    await db.refresh(version)
    await db.execute(
        insert(DatasetItem),
        [
            {
                "version_id": version.id,
                "position": position,
                "input": item.input,
                "expected": item.expected,
                "meta": item.metadata,
            }
            for position, item in enumerate(items)
        ],
    )
    return version


async def list_versions(
    db: AsyncSession, workspace_id: uuid.UUID, dataset_id: uuid.UUID
) -> Sequence[DatasetVersion]:
    dataset = await get_dataset(db, workspace_id, dataset_id)
    result = await db.scalars(
        select(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset.id)
        .order_by(DatasetVersion.version.desc())
    )
    return result.all()


async def list_items(
    db: AsyncSession,
    workspace_id: uuid.UUID,
    dataset_id: uuid.UUID,
    version_number: int,
    *,
    after: int | None,
    limit: int,
) -> tuple[Sequence[DatasetItem], int | None]:
    dataset = await get_dataset(db, workspace_id, dataset_id)
    version = await db.scalar(
        select(DatasetVersion).where(
            DatasetVersion.dataset_id == dataset.id, DatasetVersion.version == version_number
        )
    )
    if version is None:
        raise NotFoundError("Version not found.")

    query = select(DatasetItem).where(DatasetItem.version_id == version.id)
    if after is not None:
        query = query.where(DatasetItem.position > after)
    rows = (await db.scalars(query.order_by(DatasetItem.position).limit(limit + 1))).all()

    has_more = len(rows) > limit
    page = rows[:limit]
    return page, (page[-1].position if has_more else None)
