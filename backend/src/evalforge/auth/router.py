from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.auth import service
from evalforge.auth.deps import SESSION_COOKIE, CurrentPrincipal
from evalforge.auth.schemas import LoginIn, MeOut, RegisterIn, UserOut
from evalforge.core.config import Settings, get_settings
from evalforge.core.deps import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

DB = Annotated[AsyncSession, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(service.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path="/api",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn, response: Response, db: DB, settings: AppSettings) -> UserOut:
    user = await service.register_user(db, body.email, body.password)
    token = service.start_session(db, user)
    await db.commit()
    _set_session_cookie(response, token, settings)
    return UserOut.model_validate(user)


@router.post("/login")
async def login(body: LoginIn, response: Response, db: DB, settings: AppSettings) -> UserOut:
    user = await service.authenticate(db, body.email, body.password)
    token = service.start_session(db, user)
    await db.commit()
    _set_session_cookie(response, token, settings)
    return UserOut.model_validate(user)


@router.post("/demo")
async def demo(response: Response, db: DB, settings: AppSettings) -> MeOut:
    """Sign in to the showcase account with a read-only session: anyone can look around,
    nobody can start runs, change data or touch its API key."""
    user = await service.demo_user(db, settings.demo_email)
    token = service.start_session(db, user, read_only=True)
    await db.commit()
    _set_session_cookie(response, token, settings)
    return MeOut(**UserOut.model_validate(user).model_dump(), read_only=True)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    db: DB,
    session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> None:
    if session_token:
        await service.end_session(db, session_token)
        await db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/api")


@router.get("/me")
async def me(principal: CurrentPrincipal) -> MeOut:
    user = UserOut.model_validate(principal.user)
    return MeOut(**user.model_dump(), read_only=principal.read_only)
