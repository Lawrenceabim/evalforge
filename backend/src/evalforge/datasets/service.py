import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.core.errors import ConflictError, NotFoundError
from evalforge.datasets.models import Dataset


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


async def get_dataset(db: AsyncSession, workspace_id: uuid.UUID, dataset_id: uuid.UUID) -> Dataset:
    dataset = await db.scalar(
        select(Dataset).where(Dataset.id == dataset_id, Dataset.workspace_id == workspace_id)
    )
    if dataset is None:
        raise NotFoundError("Dataset not found.")
    return dataset
