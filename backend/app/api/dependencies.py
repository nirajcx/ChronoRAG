from collections.abc import AsyncIterator
from typing import Annotated

from app.services.connectivity import Services
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession


def services(request: Request) -> Services:
    return request.app.state.services


async def session(request: Request) -> AsyncIterator[AsyncSession]:
    async with services(request).session_factory() as db:
        yield db


DB = Annotated[AsyncSession, Depends(session)]
