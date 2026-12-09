import uuid

from sqlalchemy import ForeignKey, String, false
from sqlalchemy.orm import Mapped, mapped_column

from evalforge.core.db import Base, CreatedAt, UUIDPrimaryKey


class Workspace(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "workspaces"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    is_demo: Mapped[bool] = mapped_column(server_default=false())
