import uuid

from fastapi import APIRouter, Response, status

from evalforge.auth.deps import Writer
from evalforge.core.deps import DB, AppSettings
from evalforge.providers.service import require_available
from evalforge.runs import service
from evalforge.runs.report import csv_report, filename, html_report
from evalforge.runs.schemas import RatingIn, ResultOut, RunCreate, RunOut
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


@router.put("/{run_id}/results/{position}/rating", status_code=status.HTTP_204_NO_CONTENT)
async def rate_result(
    run_id: uuid.UUID,
    position: int,
    body: RatingIn,
    _: Writer,
    workspace: CurrentWorkspace,
    db: DB,
) -> None:
    await service.rate_result(db, workspace.id, run_id, position, body)
    await db.commit()


@router.delete("/{run_id}/results/{position}/rating", status_code=status.HTTP_204_NO_CONTENT)
async def clear_rating(
    run_id: uuid.UUID, position: int, _: Writer, workspace: CurrentWorkspace, db: DB
) -> None:
    await service.rate_result(db, workspace.id, run_id, position, None)
    await db.commit()


@router.get("/{run_id}/report.html")
async def download_report(run_id: uuid.UUID, workspace: CurrentWorkspace, db: DB) -> Response:
    """One page with the summary and every answer. Opens in any browser, prints to PDF."""
    run = await service.get_run(db, workspace.id, run_id)
    results = await service.list_results(db, workspace.id, run_id)
    return _download(html_report(run, results), "text/html", filename(run.name, "html"))


@router.get("/{run_id}/results.csv")
async def download_csv(run_id: uuid.UUID, workspace: CurrentWorkspace, db: DB) -> Response:
    run = await service.get_run(db, workspace.id, run_id)
    results = await service.list_results(db, workspace.id, run_id)
    return _download(csv_report(results), "text/csv", filename(run.name, "csv"))


def _download(body: str, media_type: str, name: str) -> Response:
    # "attachment" matters for safety too: the page never runs on EvalForge's own origin.
    headers = {
        "Content-Disposition": f'attachment; filename="{name}"',
        "X-Content-Type-Options": "nosniff",
    }
    return Response(body, media_type=media_type, headers=headers)
