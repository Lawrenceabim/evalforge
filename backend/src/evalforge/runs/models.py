import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from evalforge.core.db import Base, CreatedAt, UUIDPrimaryKey
from evalforge.datasets.models import DatasetVersion


class Run(UUIDPrimaryKey, CreatedAt, Base):
    """One evaluation: a model + prompt run against every item of one dataset version."""

    __tablename__ = "runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="status_known",
        ),
        CheckConstraint("provider IN ('openai', 'anthropic', 'documind')", name="provider_known"),
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    dataset_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_versions.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    provider: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    prompt_template: Mapped[str] = mapped_column(Text)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    status: Mapped[str] = mapped_column(String(20), server_default="queued")
    item_count: Mapped[int]
    completed_count: Mapped[int] = mapped_column(server_default="0")
    failed_count: Mapped[int] = mapped_column(server_default="0")
    scorer: Mapped[str] = mapped_column(String(20), server_default="exact_match")
    passed_count: Mapped[int] = mapped_column(server_default="0")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)

    # Always loaded with the run (one join), so the UI can offer "Run again" on the same data.
    dataset_version: Mapped[DatasetVersion] = relationship(lazy="joined", innerjoin=True)

    @property
    def dataset_id(self) -> uuid.UUID:
        return self.dataset_version.dataset_id

    @property
    def version(self) -> int:
        return self.dataset_version.version


class RunResult(UUIDPrimaryKey, CreatedAt, Base):
    """What the model answered for one dataset item in one run."""

    __tablename__ = "run_results"
    __table_args__ = (
        UniqueConstraint("run_id", "item_id"),
        CheckConstraint("status IN ('pending', 'succeeded', 'failed')", name="status_known"),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("dataset_items.id", ondelete="CASCADE"))
    position: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), server_default="pending")
    output: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[int | None]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    passed: Mapped[bool | None]
    judge_reason: Mapped[str | None] = mapped_column(Text)
    judge_input_tokens: Mapped[int | None]
    judge_output_tokens: Mapped[int | None]
    # A person's own verdict. It sits next to `passed` and never changes it or the score.
    human_passed: Mapped[bool | None]
    human_note: Mapped[str | None] = mapped_column(Text)
