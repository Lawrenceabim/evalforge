import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from evalforge.providers.schemas import Provider
from evalforge.runs.scoring import Scorer

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class RunCreate(BaseModel):
    dataset_id: uuid.UUID
    version: int = Field(ge=1)
    name: ShortText
    provider: Provider
    model: ShortText
    prompt_template: str = Field(min_length=1, max_length=20_000)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)  # None = model default
    max_tokens: int = Field(default=512, ge=1, le=8192)
    scorer: Scorer = "exact_match"


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_version_id: uuid.UUID
    dataset_id: uuid.UUID
    version: int
    name: str
    provider: Provider
    model: str
    prompt_template: str
    params: dict[str, Any]
    status: str
    item_count: int
    completed_count: int
    failed_count: int
    scorer: Scorer
    passed_count: int
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None


class ResultOut(BaseModel):
    position: int
    input: dict[str, Any]
    expected: Any
    status: str
    output: str | None
    error: str | None
    latency_ms: int | None
    input_tokens: int | None
    output_tokens: int | None
    passed: bool | None
    judge_reason: str | None
    judge_input_tokens: int | None
    judge_output_tokens: int | None
    cost_usd: float | None  # the answer plus its judge call; None = unknown, not free
    human_passed: bool | None
    human_note: str | None


class RatingIn(BaseModel):
    passed: bool
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2_000)] = ""
