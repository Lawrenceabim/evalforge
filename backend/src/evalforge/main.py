from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from sqlalchemy import text

from evalforge.auth.router import router as auth_router
from evalforge.core.config import Settings, get_settings
from evalforge.core.db import create_engine, create_sessionmaker
from evalforge.core.errors import register_error_handlers  # ← new import
from evalforge.core.middleware import request_id_middleware
from evalforge.datasets.router import router as datasets_router
from evalforge.providers.router import router as providers_router
from evalforge.runs.router import router as runs_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    engine = create_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield  # the app runs here
        await engine.dispose()  # close all pooled connections on shutdown

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.sessionmaker = create_sessionmaker(engine)
    app.middleware("http")(request_id_middleware)
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(datasets_router)
    app.include_router(providers_router)
    app.include_router(runs_router)  # ← new line, right under the middleware line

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
