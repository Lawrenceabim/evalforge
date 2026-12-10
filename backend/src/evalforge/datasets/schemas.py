import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, StringConstraints

DatasetName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class DatasetCreate(BaseModel):
    name: DatasetName
    description: str = Field(default="", max_length=2000)


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    created_at: datetime


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: int
    item_count: int
    created_at: datetime


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    input: dict[str, Any]
    expected: Any
    metadata: dict[str, Any] = Field(validation_alias=AliasChoices("meta", "metadata"))


class ItemPage(BaseModel):
    items: list[ItemOut]
    next_cursor: int | None
