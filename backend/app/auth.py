import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import delete, func, select

from app.accounts import authenticate, bootstrap
from app.api.dependencies import DB
from app.core.config import settings
from app.core.responses import Success
from app.tables import User, UserSession

COOKIE = "chronorag_session"
COOKIE_PATH = "/api/v1"
TTL = timedelta(hours=12)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Account(BaseModel):
    id: UUID
    username: str


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: SecretStr = Field(min_length=1, max_length=512)


def check_origin(request: Request):
    origin = request.headers.get("origin")
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and origin
        and origin not in settings().cors_origins
        and origin != str(request.base_url).rstrip("/")
    ):
        raise HTTPException(403, "Untrusted request origin")


router = APIRouter(prefix="/auth", tags=["Accounts"], dependencies=[Depends(check_origin)])


async def account(request: Request, db: DB) -> Account:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Sign in to continue")
    user = await db.scalar(
        select(User)
        .join(UserSession)
        .where(UserSession.token_hash == token_hash(token), UserSession.expires_at > func.now())
    )
    if user is None:
        raise HTTPException(401, "Sign in to continue")
    return Account(id=user.id, username=user.username)


CurrentAccount = Annotated[Account, Depends(account)]


@router.post("/login")
async def login(payload: Login, request: Request, response: Response, db: DB) -> Success[Account]:
    user = await authenticate(db, payload.username, payload.password.get_secret_value())
    if user is None:
        raise HTTPException(401, "Incorrect username or password")

    token = secrets.token_urlsafe(32)
    previous = request.cookies.get(COOKIE, "")
    await db.execute(
        delete(UserSession).where(
            (UserSession.expires_at <= func.now())
            | (UserSession.token_hash == token_hash(previous))
        )
    )
    db.add(
        UserSession(
            token_hash=token_hash(token), user_id=user.id, expires_at=datetime.now(UTC) + TTL
        )
    )
    await db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(TTL.total_seconds()),
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path=COOKIE_PATH,
    )
    return Success(data=Account(id=user.id, username=user.username))


@router.get("/me")
async def me(user: CurrentAccount) -> Success[Account]:
    return Success(data=user)


@router.post("/logout")
async def logout(request: Request, response: Response, db: DB) -> Success[None]:
    await db.execute(
        delete(UserSession).where(
            UserSession.token_hash == token_hash(request.cookies.get(COOKIE, ""))
        )
    )
    await db.commit()
    response.delete_cookie(
        COOKIE,
        path=COOKIE_PATH,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    return Success(data=None)


if __name__ == "__main__":
    asyncio.run(bootstrap())
