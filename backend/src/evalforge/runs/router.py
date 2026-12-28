import uuid

from fastapi import APIRouter, status

from evalforge.auth.deps import Writer
from evalforge.core.deps import DB, AppSettings
from evalforge.providers.service import require_available
from evalforge.runs import service
from evalforge.runs.schemas import ResultOut, RunCreate, RunOut
from evalforge.workspaces.deps import CurrentWorkspace

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_run(
    body: RunCreate, _: Writer, workspace: CurrentWorkspace, db: DB, settings: AppSettings
) -> RunOut:
    require_available(settings, body.provider)
    run = await service.create_run(db, workspace.id, body)
    await db.commit()
    return RunOut.model_validate(run)


@router.get("")
async def list_runs(workspace: CurrentWorkspace, db: DB) -> list[RunOut]:
    runs = await service.list_runs(db, workspace.id)
    return [RunOut.model_validate(r) for r in runs]


@router.get("/{run_id}")
async def get_run(run_id: uuid.UUID, workspace: CurrentWorkspace, db: DB) -> RunOut:
    return RunOut.model_validate(await service.get_run(db, workspace.id, run_id))


@router.get("/{run_id}/results")
async def list_results(run_id: uuid.UUID, workspace: CurrentWorkspace, db: DB) -> list[ResultOut]:
    return await service.list_results(db, workspace.id, run_id)
