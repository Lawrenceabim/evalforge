import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from sqlalchemy import text

from evalforge.auth.router import router as auth_router
from evalforge.core.config import Settings, get_settings
from evalforge.core.crypto import check_keypair
from evalforge.core.db import create_engine, create_sessionmaker
from evalforge.core.errors import register_error_handlers
from evalforge.core.middleware import request_id_middleware
from evalforge.datasets.router import router as datasets_router
from evalforge.providers.router import router as providers_router
from evalforge.runs.router import router as runs_router
from evalforge.worker import require_private_key, run_forever


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    # A broken key should stop the deploy now, not fail every run later.
    try:
        private = settings.key_encryption_private_key
        check_keypair(
            settings.key_encryption_public_key,
            private.get_secret_value() if private else None,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    engine = create_engine(settings.database_url)
    sessions = create_sessionmaker(engine)
    # Free hosts have no separate worker process: with RUN_WORKER=true the API runs the
    # same job loop in the background. Check the key now, so a bad config fails at boot.
    worker_key = require_private_key(settings) if settings.run_worker else None

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        stopping = asyncio.Event()
        worker = None
        if worker_key is not None:
            worker = asyncio.create_task(run_forever(sessions, worker_key, stopping))
        yield  # the app runs here
        stopping.set()  # let the worker finish its current job, then stop
        if worker is not None:
            await worker
        await engine.dispose()  # close all pooled connections on shutdown

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.sessionmaker = sessions
    app.middleware("http")(request_id_middleware)
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(datasets_router)
    app.include_router(providers_router)
    app.include_router(runs_router)

    @app.get("/api/healthz", tags=["ops"])
    async def healthz() -> dict[str, str]:
        """Liveness: the process is up. Never touches the database."""
        return {"status": "ok"}

    @app.get("/api/readyz", tags=["ops"])
    async def readyz(response: Response) -> dict[str, str]:
        """Readiness: the app can serve traffic, i.e. the database answers."""
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return {"status": "unavailable", "database": "unreachable"}
        return {"status": "ok", "database": "ok"}

    return app
