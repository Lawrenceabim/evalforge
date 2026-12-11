from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from evalforge.auth.models import AuthSession, User
from evalforge.auth.security import (
    DUMMY_HASH,
    hash_password,
    hash_token,
    new_session_token,
    verify_password,
)
from evalforge.core.errors import ConflictError, NotFoundError, UnauthorizedError
from evalforge.workspaces.models import Workspace

SESSION_LIFETIME = timedelta(days=14)
INVALID_LOGIN = "Invalid email or password."


async def register_user(db: AsyncSession, email: str, password: str) -> User:
    password_hash = await run_in_threadpool(hash_password, password)
    user = User(email=email, password_hash=password_hash)
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:
        raise ConflictError("An account with this email already exists.") from exc
    await db.refresh(user)
    db.add(Workspace(owner_id=user.id, name="Personal"))
    return user


async def authenticate(db: AsyncSession, email: str, password: str) -> User:
    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        await run_in_threadpool(verify_password, password, DUMMY_HASH)
        raise UnauthorizedError(INVALID_LOGIN)
    if not await run_in_threadpool(verify_password, password, user.password_hash):
        raise UnauthorizedError(INVALID_LOGIN)
    return user


async def demo_user(db: AsyncSession, demo_email: str | None) -> User:
    user = None
    if demo_email:
        user = await db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        raise NotFoundError("The demo isn't available right now.")
    return user


def start_session(db: AsyncSession, user: User, *, read_only: bool = False) -> str:
    token = new_session_token()
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            read_only=read_only,
            expires_at=datetime.now(UTC) + SESSION_LIFETIME,
        )
    )
    return token


async def end_session(db: AsyncSession, token: str) -> None:
    await db.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == hash_token(token), AuthSession.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )
