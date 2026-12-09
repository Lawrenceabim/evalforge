import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from evalforge.auth.models import AuthSession, User
from evalforge.auth.security import hash_token
from evalforge.core.deps import get_db
from evalforge.core.errors import ForbiddenError, UnauthorizedError

SESSION_COOKIE = "evalforge_session"


@dataclass(frozen=True)
class Principal:
    """Who is making this request."""

    user: User
    session_id: uuid.UUID
    read_only: bool


async def get_principal(
    db: Annotated[AsyncSession, Depends(get_db)],
    session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Principal:
    if not session_token:
        raise UnauthorizedError("Not logged in.")
    row = (
        await db.execute(
            select(AuthSession, User)
            .join(User, User.id == AuthSession.user_id)
            .where(
                AuthSession.token_hash == hash_token(session_token),
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > func.now(),
            )
        )
    ).first()
    if row is None:
        raise UnauthorizedError("Session expired or invalid.")
    auth_session, user = row
    return Principal(user=user, session_id=auth_session.id, read_only=auth_session.read_only)


CurrentPrincipal = Annotated[Principal, Depends(get_principal)]


async def require_writer(principal: CurrentPrincipal) -> Principal:
    if principal.read_only:
        raise ForbiddenError("This session is read-only.")
    return principal


Writer = Annotated[Principal, Depends(require_writer)]
