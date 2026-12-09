from typing import Annotated

from fastapi import Depends
from sqlalchemy import select

from evalforge.auth.deps import CurrentPrincipal
from evalforge.core.deps import DB
from evalforge.core.errors import NotFoundError
from evalforge.workspaces.models import Workspace


async def get_current_workspace(principal: CurrentPrincipal, db: DB) -> Workspace:
    workspace = await db.scalar(
        select(Workspace)
        .where(Workspace.owner_id == principal.user.id)
        .order_by(Workspace.created_at)
        .limit(1)
    )
    if workspace is None:
        raise NotFoundError("No workspace found.")
    return workspace


CurrentWorkspace = Annotated[Workspace, Depends(get_current_workspace)]
